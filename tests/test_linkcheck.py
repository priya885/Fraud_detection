"""Run from the project folder:  python -m unittest discover tests -v
The network is simulated, so these tests give the same result online or offline."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import linkcheck

OK_PAGE = {"error": None, "final": "https://www.real-co.com/careers", "chain": ["https://www.real-co.com/careers"], "status": 200,
           "title": "Careers", "text": "Join our engineering team in Chennai.", "has_password_field": False}

def run(url="https://www.real-co.com/careers", online=True, dns="ok", rdap=None, page=None, main_dns="ok", live=True):
    """dns: state for the typed host; main_dns: state for the registered (main) domain when it differs."""
    rd = rdap or {"state": "unknown", "age_days": None, "created": None}
    def fake_dns(host):
        info, _ = linkcheck.normalise(url)
        return (dns if host == info["host"] else main_dns), None
    with mock.patch.object(linkcheck, "internet_ok", return_value=online), mock.patch.object(linkcheck, "_dns", side_effect=fake_dns), \
         mock.patch.object(linkcheck, "rdap_lookup", return_value=rd), mock.patch.object(linkcheck, "fetch_page", return_value=page or OK_PAGE):
        return linkcheck.analyse(url, live=live)

def text(r): return " ".join(m for _, m in r["reasons"])
def levels(r): return {l for l, _ in r["reasons"]}

class LinkCheckTests(unittest.TestCase):
    def test_non_existent_website_is_high_risk_with_reason(self):
        r = run("https://fakejobsite12345.com/apply", dns="nxdomain")
        self.assertGreaterEqual(r["score"], 60); self.assertEqual(r["verdict"], "Likely FAKE"); self.assertIs(r["exists"], False)
        self.assertIn("does not exist", text(r)); self.assertIn("not registered", text(r)); self.assertIn("high", levels(r))

    def test_missing_subdomain_of_a_real_site(self):
        r = run("https://jobs.real-co.com/apply", dns="nxdomain", main_dns="ok")
        self.assertGreaterEqual(r["score"], 50); self.assertIn("main website real-co.com exists", text(r))

    def test_registered_but_no_website_online(self):
        r = run("https://soon-live-jobs.com", dns="nxdomain", rdap={"state": "registered", "age_days": 10, "created": "2026-12-20"})
        self.assertEqual(r["verdict"], "Likely FAKE"); self.assertIn("registered", text(r)); self.assertIn("10 days ago", text(r)); self.assertIn("2026-12-20", text(r))

    def test_recently_created_website_says_so(self):
        r = run(rdap={"state": "registered", "age_days": 12, "created": "2026-12-18"})
        self.assertGreaterEqual(r["score"], 30); self.assertIn("Recently created", text(r)); self.assertIn("12 days ago", text(r)); self.assertIn("2026-12-18", text(r))
        self.assertEqual((r["age_days"], r["created"], r["exists"]), (12, "2026-12-18", True))

    def test_age_bands(self):
        for age, label in ((60, "Very new website"), (150, "New website")):
            r = run(rdap={"state": "registered", "age_days": age, "created": "2026-01-01"}); self.assertIn(label, text(r)); self.assertGreaterEqual(r["score"], 15)

    def test_old_established_site_is_clean(self):
        r = run(rdap={"state": "registered", "age_days": 3650, "created": "2016-01-01"})
        self.assertEqual(r["verdict"], "Looks Genuine"); self.assertIn("about 10 years", text(r))

    def test_offline_never_blames_the_website(self):
        r = run("https://fakejobsite.com", online=False, dns="nxdomain")
        self.assertEqual(r["score"], 0); self.assertIs(r["exists"], None); self.assertFalse(r["live_checked"])
        self.assertIn("No internet connection", text(r)); self.assertNotIn("does not exist", text(r))

    def test_temporary_dns_failure_is_not_a_verdict(self):
        r = run(dns="temp"); self.assertIs(r["exists"], None); self.assertIn("temporary network problem", text(r)); self.assertEqual(r["score"], 0)

    def test_unknown_age_is_stated(self):
        self.assertIn("registration date could not be checked", text(run()))

    def test_page_not_found(self):
        r = run(page=dict(OK_PAGE, status=404)); self.assertIn("Page not found (HTTP 404)", text(r)); self.assertGreaterEqual(r["score"], 20)

    def test_redirect_to_non_existent_site(self):
        r = run(page={"error": "dns", "chain": ["a", "b"]}); self.assertIn("redirects to a website that does not exist", text(r)); self.assertGreaterEqual(r["score"], 30)

    def test_site_that_does_not_respond(self):
        r = run(page={"error": "unreachable", "chain": ["a"]}); self.assertIn("did not respond", text(r))

    def test_live_off_is_explained_and_scores_unchanged(self):
        off = run("http://naukri-jobs-apply.xyz/registration-fee-payment", live=False)
        self.assertIn("Live check is off", text(off)); self.assertEqual(off["score"], 69); self.assertEqual(off["verdict"], "Likely FAKE")

    def test_static_scores_unchanged(self):
        for url, score in (("https://www.naukri.com/jobs", 0), ("https://bit.ly/3abc", 30), ("http://192.168.1.5/job", 37), ("https://careers.google.com/jobs", 0)):
            self.assertEqual(run(url, live=False)["score"], score, url)

    def test_invalid_input_still_rejected(self):
        for bad in ("", "hello", "ftp://x.com"): self.assertIn("error", linkcheck.analyse(bad))

    def test_dns_classifier(self):
        import socket
        with mock.patch("socket.getaddrinfo", side_effect=socket.gaierror(socket.EAI_NONAME, "no")): self.assertEqual(linkcheck._dns("x.invalid")[0], "nxdomain")
        with mock.patch("socket.getaddrinfo", side_effect=socket.gaierror(socket.EAI_AGAIN, "again")): self.assertEqual(linkcheck._dns("x.com")[0], "temp")
        with mock.patch("socket.getaddrinfo", side_effect=UnicodeError("label too long")): self.assertEqual(linkcheck._dns("a" * 70 + ".com")[0], "nxdomain")
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("1.2.3.4", 0))]): self.assertEqual(linkcheck._dns("x.com")[0], "ok")

    def test_internet_probe(self):
        linkcheck._NET.update(t=0.0, ok=False)
        with mock.patch.object(linkcheck, "_dns", return_value=("temp", None)): self.assertFalse(linkcheck.internet_ok())
        linkcheck._NET.update(t=0.0, ok=False)
        with mock.patch.object(linkcheck, "_dns", return_value=("ok", [])): self.assertTrue(linkcheck.internet_ok())
        linkcheck._NET.update(t=0.0, ok=False)

if __name__ == "__main__":
    unittest.main()

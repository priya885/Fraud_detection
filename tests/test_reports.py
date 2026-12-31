"""Run from the project folder:  python -m unittest discover tests -v"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import auth, companies, reports

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); auth.DB = os.path.join(self.dir.name, "t.db"); auth.init_db()
        auth.create_first_admin("boss", "boss@x.com", "AdminPass1", "q", "a"); self.admin = auth.login("boss", "AdminPass1")
        self.users = []
        for n in range(1, 4):
            auth.signup(f"user{n}", f"user{n}@x.com", "password1", "q", "a"); self.users.append(auth.login(f"user{n}", "password1"))
    def tearDown(self): self.dir.cleanup()
    def rep(self, i=0, url="http://naukri-jobs-apply.xyz/apply?id=7", cat=None, comment=""):
        return reports.submit_report(self.users[i], url, cat or reports.CATEGORIES[0], comment)

    def test_report_is_visible_to_others_and_grouped(self):
        self.assertTrue(self.rep(0)[0]); self.assertTrue(self.rep(1, "https://naukri-jobs-apply.xyz/other")[0])
        sites = reports.public_sites(); self.assertEqual(len(sites), 1)
        self.assertEqual((sites[0]["key"], sites[0]["count"]), ("naukri-jobs-apply.xyz", 2))
        self.assertNotIn("?", sites[0]["example_url"])

    def test_public_data_is_anonymous_and_masked(self):
        self.rep(0, comment="They asked me to call +91 98765 43210, mail hr@scam.com or open http://scam.com/pay")
        site = reports.public_sites()[0]; text = " ".join(site["comments"])
        for leak in ("98765", "hr@scam.com", "http://scam.com", "user1"): self.assertNotIn(leak, text)
        self.assertNotIn("user_id", site); self.assertNotIn("username", site)

    def test_one_report_per_user_per_site_and_validation(self):
        self.assertTrue(self.rep(0)[0]); self.assertFalse(self.rep(0, "https://naukri-jobs-apply.xyz/x")[0])
        self.assertFalse(self.rep(1, cat="bogus")[0]); self.assertFalse(self.rep(1, cat="Other", comment="short")[0])
        self.assertFalse(self.rep(1, url="not a url")[0]); self.assertFalse(self.rep(1, comment="x" * 501)[0])

    def test_daily_limit(self):
        for n in range(reports.MAX_PER_DAY): self.assertTrue(self.rep(0, f"https://scam{n}-jobs.xyz")[0])
        self.assertFalse(self.rep(0, "https://one-more-scam.xyz")[0])

    def test_only_job_seekers_can_report(self):
        for viewer in (None, self.admin, {"id": 999, "role": "user"}):
            with self.assertRaises(PermissionError): reports.submit_report(viewer, "https://bad-site.xyz", reports.CATEGORIES[0])

    def test_protected_websites_cannot_be_reported(self):
        self.assertFalse(self.rep(0, "https://www.linkedin.com/jobs/view/1")[0])
        companies.register_company({"username": "acme", "email": "hr@acme.com", "password": "Strong#123", "question": "q", "answer": "b", "name": "Acme Systems",
            "registration_no": "U72900TN2015PTC100001", "industry": "Other", "size": "1-10", "website": "https://www.acme.com", "phone": "+91 44 1234 5678",
            "address": "Chennai", "description": "Acme Systems builds logistics software for retailers and employs engineers across India since 2015.", "contact_person": "A", "designation": "", "linkedin": ""}, None)
        cid = companies.list_companies(self.admin)[0]["id"]; self.assertTrue(self.rep(0, "https://www.acme.com")[0])      # pending company: still reportable
        companies.decide(self.admin, cid, "approve", manual={k: True for k in companies.MANUAL_CHECKS})
        ok, msg = self.rep(1, "https://www.acme.com"); self.assertFalse(ok); self.assertIn("verified by JobShield", msg)

    def test_shared_hosts_are_grouped_per_page(self):
        self.rep(0, "https://bit.ly/abc1"); self.rep(1, "https://bit.ly/xyz2")
        self.assertEqual(sorted(s["key"] for s in reports.public_sites()), ["bit.ly/abc1", "bit.ly/xyz2"])

    def test_withdraw_only_own_report(self):
        self.rep(0); rid = reports.my_reports(self.users[0])[0]["id"]
        self.assertFalse(reports.withdraw(self.users[1], rid)[0]); self.assertEqual(len(reports.public_sites()), 1)
        self.assertTrue(reports.withdraw(self.users[0], rid)[0]); self.assertEqual(reports.public_sites(), [])

    def test_admin_moderation(self):
        self.rep(0, comment="abusive text"); self.rep(1)
        rows = reports.admin_reports(self.admin); self.assertEqual({r["username"] for r in rows}, {"user1", "user2"})
        bad = [r for r in rows if r["username"] == "user1"][0]["id"]
        self.assertFalse(reports.hide_report(self.admin, bad, "")[0]); self.assertTrue(reports.hide_report(self.admin, bad, "Abusive comment")[0])
        self.assertEqual(reports.public_sites()[0]["count"], 1); self.assertEqual(len(reports.admin_reports(self.admin, "hidden")), 1)
        self.assertTrue(reports.restore_report(self.admin, bad)[0]); self.assertEqual(reports.public_sites()[0]["count"], 2)

    def test_confirm_and_dismiss(self):
        self.rep(0); key = reports.public_sites()[0]["key"]
        reports.set_site_verdict(self.admin, key, "confirmed", "verified"); self.assertEqual(reports.public_sites()[0]["verdict"], "confirmed")
        reports.set_site_verdict(self.admin, key, "dismissed"); self.assertEqual(reports.public_sites(), [])
        reports.set_site_verdict(self.admin, key, None); self.assertEqual(len(reports.public_sites()), 1)
        self.assertFalse(reports.set_site_verdict(self.admin, key, "weird")[0])

    def test_admin_functions_are_admin_only(self):
        self.rep(0)
        for viewer in (None, self.users[0], {"id": self.users[0]["id"], "role": "admin"}):
            for call in (reports.admin_sites, reports.counts, reports.admin_reports, lambda v: reports.hide_report(v, 1, "x"),
                         lambda v: reports.restore_report(v, 1), lambda v: reports.set_site_verdict(v, "a", "confirmed")):
                with self.assertRaises(PermissionError): call(viewer)

    def test_search_and_sort(self):
        self.rep(0, "https://alpha-scam.xyz"); self.rep(1, "https://beta-scam.xyz"); self.rep(2, "https://beta-scam.xyz")
        self.assertEqual(reports.public_sites()[0]["key"], "beta-scam.xyz"); self.assertEqual([s["key"] for s in reports.public_sites("alpha")], ["alpha-scam.xyz"])

if __name__ == "__main__":
    unittest.main()

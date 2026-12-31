"""Run from the project folder:  python -m unittest discover tests -v"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import auth, companies, config

PDF = ("proof.pdf", b"%PDF-1.4 demo")

def form(n=1, **chg):
    f = {"username": f"acme{n}", "email": f"hr@acme{n}.com", "password": "Strong#123", "question": "q", "answer": "blue",
         "name": f"Acme Systems {n}", "registration_no": f"U72900TN2015PTC10{n:04d}", "industry": "Information Technology",
         "size": "51-200", "website": f"https://www.acme{n}.com", "phone": "+91 44 1234 5678", "address": "Guindy, Chennai",
         "description": "Acme Systems builds logistics software for retailers and employs engineers across India since 2015.",
         "contact_person": "A. Kumar", "designation": "HR Manager", "linkedin": ""}
    f.update(chg); return f

class CompanyTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        auth.DB = os.path.join(self.dir.name, "t.db"); auth.init_db()
        auth.create_first_admin("boss", "boss@jobshield.test", "AdminPass1", "q", "a")
        self.admin = auth.login("boss", "AdminPass1")
        auth.signup("seeker", "seeker@x.com", "seeker12", "q", "a"); self.seeker = auth.login("seeker", "seeker12")
    def tearDown(self): self.dir.cleanup()

    def apply(self, n=1, **chg):
        ok, msg = companies.register_company(form(n, **chg), PDF); self.assertTrue(ok, msg)
        return companies.list_companies(self.admin, "pending")[0]["id"] if n == 1 else [c for c in companies.list_companies(self.admin) if c["name"].endswith(str(n))][0]["id"]
    def approve(self, cid):
        return companies.decide(self.admin, cid, "approve", manual={k: True for k in companies.MANUAL_CHECKS})

    # ---- visibility for job seekers
    def test_pending_and_declined_never_public(self):
        a, b = self.apply(1), self.apply(2)
        self.assertEqual(companies.public_companies(), [])
        self.assertTrue(self.approve(a)[0])
        self.assertTrue(companies.decide(self.admin, b, "decline", internal="Fake registration number")[0])
        names = [c["name"] for c in companies.public_companies()]
        self.assertEqual(names, ["Acme Systems 1"])

    def test_public_record_has_no_private_fields(self):
        self.approve(self.apply(1))
        rec = companies.public_companies()[0]
        for secret in ("registration_no", "phone", "email", "contact_person", "internal_note", "doc_data", "status", "checks"):
            self.assertNotIn(secret, rec)

    def test_public_search(self):
        self.approve(self.apply(1)); self.assertEqual(len(companies.public_companies("acme")), 1); self.assertEqual(companies.public_companies("zzz"), [])

    # ---- admin-only operations
    def test_non_admins_are_blocked(self):
        cid = self.apply(1)
        company_user = auth.login("acme1", "Strong#123")
        forged = {"id": self.seeker["id"], "role": "admin"}            # role claimed in session but not admin in the database
        for viewer in (None, self.seeker, company_user, forged):
            for call in (lambda v: companies.list_companies(v), lambda v: companies.counts(v), lambda v: companies.get_document(v, cid),
                         lambda v: companies.decide(v, cid, "approve", manual={}), lambda v: companies.reopen(v, cid)):
                with self.assertRaises(PermissionError): call(viewer)

    def test_approve_needs_all_manual_checks(self):
        cid = self.apply(1)
        ok, msg = companies.decide(self.admin, cid, "approve", manual={companies.MANUAL_CHECKS[0]: True})
        self.assertFalse(ok); self.assertEqual(companies.public_companies(), [])

    def test_decline_needs_reason_and_lands_in_fake_list(self):
        cid = self.apply(1)
        self.assertFalse(companies.decide(self.admin, cid, "decline")[0])
        self.assertTrue(companies.decide(self.admin, cid, "decline", internal="Registration number not found on MCA")[0])
        fake = companies.list_companies(self.admin, "declined"); self.assertEqual([c["name"] for c in fake], ["Acme Systems 1"])
        self.assertEqual(companies.counts(self.admin)["declined"], 1)

    def test_revoke_and_reopen(self):
        cid = self.apply(1); self.approve(cid)
        self.assertTrue(companies.decide(self.admin, cid, "decline", internal="Complaint verified")[0]); self.assertEqual(companies.public_companies(), [])
        self.assertTrue(companies.reopen(self.admin, cid)[0]); self.assertEqual(companies.counts(self.admin)["pending"], 1)
        self.assertEqual([a["action"] for a in companies.audit_log(self.admin, cid)], ["reopened", "revoked", "approved"])

    def test_document_only_for_admin(self):
        cid = self.apply(1); self.assertEqual(companies.get_document(self.admin, cid)[0], "proof.pdf")

    # ---- what the company itself can see
    def test_company_sees_status_and_message_but_not_internal_notes(self):
        cid = self.apply(1)
        companies.decide(self.admin, cid, "decline", message="Details could not be verified", internal="Looks like repeat fraudster")
        own = companies.get_own(auth.login("acme1", "Strong#123")["id"])
        self.assertEqual(own["status"], "declined"); self.assertEqual(own["message_to_company"], "Details could not be verified")
        for secret in ("internal_note", "checks", "doc_data", "reviewed_by"): self.assertNotIn(secret, own)

    def test_profile_edit_rules(self):
        cid = self.apply(1); uid = auth.login("acme1", "Strong#123")["id"]
        self.assertTrue(companies.update_own_profile(uid, {"phone": "+91 98765 43210", "address": "Chennai"})[0])
        self.assertFalse(companies.update_own_profile(uid, {"description": "Earn money fast: pay a registration fee and join today with us for guaranteed income."})[0])
        companies.update_own_profile(uid, {"website": "https://evil.example", "name": "Other Name"})       # locked fields are ignored
        own = companies.get_own(uid); self.assertEqual(own["website"], "https://www.acme1.com"); self.assertEqual(own["name"], "Acme Systems 1")
        companies.decide(self.admin, cid, "decline", internal="not genuine")
        self.assertFalse(companies.update_own_profile(uid, {"phone": "+91 98765 43211"})[0])

    # ---- registration rules
    def test_declined_company_cannot_register_again(self):
        companies.decide(self.admin, self.apply(1), "decline", internal="fake registration")
        for chg in ({"username": "again", "email": "x@other.com", "website": "https://other-site.com"},          # same registration number
                    {"username": "again", "email": "x@other.com", "registration_no": "U11111TN2020PTC999999"}):    # same website
            ok, msg = companies.register_company(form(1, **chg), PDF); self.assertFalse(ok); self.assertIn("unable to accept", msg)

    def test_duplicates_and_validation(self):
        self.apply(1)
        self.assertFalse(companies.register_company(form(1, username="other", email="o@o.com"), PDF)[0])
        self.assertFalse(companies.register_company(form(2, password="short"), PDF)[0])
        self.assertFalse(companies.register_company(form(2, website="notaurl"), PDF)[0])
        self.assertFalse(companies.register_company(form(2, phone="abc"), PDF)[0])
        self.assertFalse(companies.register_company(form(2, description="too short"), PDF)[0])
        self.assertFalse(companies.register_company(form(2), ("virus.exe", b"MZ"))[0])
        self.assertFalse(companies.register_company(form(2), ("fake.pdf", b"not a pdf"))[0])
        self.assertFalse(companies.register_company(form(2), ("big.pdf", b"%PDF" + b"0" * (6 * 1024 * 1024)))[0])
        self.assertTrue(companies.register_company(form(2), None)[0])

    # ---- portals / accounts
    def test_login_is_separated_by_role(self):
        self.apply(1)
        self.assertEqual(auth.login_as("seeker", "seeker12", "user")[0]["role"], "user")
        for name, pw, wrong in (("seeker", "seeker12", "admin"), ("boss", "AdminPass1", "user"), ("acme1", "Strong#123", "user"), ("boss", "AdminPass1", "company")):
            user, err = auth.login_as(name, pw, wrong); self.assertIsNone(user); self.assertIn("account", err)
        self.assertEqual(auth.login_as("boss", "wrong", "admin")[1], "Invalid username or password.")

    def test_first_admin_rules(self):
        self.assertFalse(auth.create_first_admin("second", "s@x.com", "AdminPass2", "q", "a")[0])
        auth.DB = os.path.join(self.dir.name, "t2.db"); auth.init_db(); self.assertFalse(auth.admin_exists())
        old = config.ADMIN_SETUP_CODE; config.ADMIN_SETUP_CODE = "letmein"
        try:
            self.assertFalse(auth.create_first_admin("admin1", "admin1@x.com", "AdminPass1", "q", "a", "wrong")[0])
            self.assertFalse(auth.create_first_admin("admin1", "admin1@x.com", "short", "q", "a", "letmein")[0])
            self.assertTrue(auth.create_first_admin("admin1", "admin1@x.com", "AdminPass1", "q", "a", "letmein")[0])
        finally: config.ADMIN_SETUP_CODE = old

    def test_signup_never_creates_admin(self):
        auth.DB = os.path.join(self.dir.name, "t3.db"); auth.init_db()
        auth.signup("first", "first@x.com", "first123", "q", "a"); self.assertEqual(auth.login("first", "first123")["role"], "user")

    def test_deleting_company_user_keeps_declined_record_only(self):
        a, b = self.apply(1), self.apply(2)
        companies.decide(self.admin, a, "decline", internal="fake registration"); self.approve(b)
        for u in auth.all_users():
            if u["role"] == "company": auth.delete_user(u["id"])
        self.assertEqual([c["name"] for c in companies.list_companies(self.admin)], ["Acme Systems 1"]); self.assertEqual(companies.public_companies(), [])

if __name__ == "__main__":
    unittest.main()

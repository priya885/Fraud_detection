"""Run from the project folder:  python -m unittest discover tests -v"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config, detector

BASE = {"Job Title": "Software Engineer", "Company Name": "Example Tech Pvt Ltd", "Location": "Chennai",
        "Company Profile": "Example Tech builds logistics software for retailers across India with 120 engineers.",
        "Job Description": "You will build REST APIs in Python, write unit tests, review code and join daily stand-ups. " * 4,
        "Requirements": "B.E. in Computer Science, Python and SQL knowledge", "Benefits": "Health insurance, flexible hours",
        "Industry": "IT", "Job Function": "Engineering"}

def run(**chg):
    f = dict(BASE); f.update(chg)
    return detector.analyse(f)

def desc(extra):
    return {"Job Description": BASE["Job Description"] + " " + extra}

class DetectorTests(unittest.TestCase):
    def setUp(self):
        self._saved = detector._model
        detector._model = False            # test the rule engine on its own

    def tearDown(self):
        detector._model = self._saved

    def test_normal_posting_is_genuine(self):
        r = run(); self.assertEqual(r["verdict"], "Looks Genuine"); self.assertEqual(r["score"], 0)

    def test_classic_scam_is_fake(self):
        r = run(**{"Company Profile": "", "Job Description": "Earn $500 per day from home. Pay a registration fee. Contact us on WhatsApp hr@gmail.com"})
        self.assertEqual(r["verdict"], "Likely FAKE"); self.assertGreaterEqual(r["score"], config.RISK_FAKE)

    def test_whole_word_matching(self):
        reasons = " ".join(m for _, m in run(**desc("Please contact now. We use React now and you will learn $ skills."))["reasons"])
        self.assertNotIn("act now", reasons); self.assertNotIn("earn $", reasons)

    def test_real_phrases_still_match(self):
        reasons = " ".join(m for _, m in run(**desc("Act now! Earn $500 weekly."))["reasons"])
        self.assertIn("act now", reasons); self.assertIn("earn $", reasons)

    def test_rupee_pay_scams_are_flagged(self):
        for txt in ("Earn Rs. 5000 per day from home.", "Earn ₹5,000/day guaranteed.", "INR 20000 per week easy work"):
            msgs = " ".join(m for _, m in run(**desc(txt))["reasons"])
            self.assertIn("Unrealistically high pay", msgs, txt)

    def test_normal_rupee_wage_not_flagged(self):
        msgs = " ".join(m for _, m in run(**desc("Daily wage Rs. 800 per day for site work."))["reasons"])
        self.assertNotIn("Unrealistically high pay", msgs)

    def test_free_email_providers(self):
        for mail in ("a@gmail.com", "a@protonmail.com", "a@yahoo.in", "a@icloud.com"):
            msgs = " ".join(m for _, m in run(**desc("Send CV to " + mail))["reasons"])
            self.assertIn("free email", msgs, mail)

    def test_company_email_not_flagged(self):
        msgs = " ".join(m for _, m in run(**desc("Send CV to careers@exampletech.com"))["reasons"])
        self.assertNotIn("free email", msgs)

    def test_score_bounds_and_odd_input(self):
        for chg in ({"Job Description": "x" * 50000}, {"Job Title": "डेटा 🚀 <script>alert(1)</script>"}, {k: "" for k in BASE}):
            r = run(**chg); self.assertTrue(0 <= r["score"] <= 100)

    def test_verdict_boundaries(self):
        orig = detector._rule_analysis
        try:
            for score, verdict in ((29, "Looks Genuine"), (30, "Suspicious"), (59, "Suspicious"), (60, "Likely FAKE")):
                detector._rule_analysis = lambda f, s=score: (s, [])
                self.assertEqual(detector.analyse(BASE)["verdict"], verdict, score)
        finally:
            detector._rule_analysis = orig

    def test_ml_blend(self):
        class Stub:
            def predict_proba(self, X): return [[0.2, 0.8]]
        detector._model = Stub()
        orig = detector._rule_analysis; detector._rule_analysis = lambda f: (50, [("med", "x")])
        try:
            r = detector.analyse(BASE)
        finally:
            detector._rule_analysis = orig
        self.assertEqual(r["score"], round(0.6 * 80 + 0.4 * 50)); self.assertIn("ML model", r["source"])

    def test_broken_model_falls_back_to_rules(self):
        class Bad:
            def predict_proba(self, X): raise ValueError("boom")
        detector._model = Bad()
        self.assertEqual(detector.analyse(BASE)["source"], "Rule-based engine")

if __name__ == "__main__":
    unittest.main()

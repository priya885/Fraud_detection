"""Fake-job detection: trained model (fraud_model.pkl) blended with explainable rules."""
import os, re
import config

FIELDS = ["Job Title", "Company Name", "Location", "Company Profile", "Job Description",
          "Requirements", "Benefits", "Industry", "Job Function"]

BASE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATHS = ["fraud_model.pkl", "dataset/fraud_model.pkl", "../fraud_model.pkl",
               os.path.join(BASE, "fraud_model.pkl"), os.path.join(BASE, "dataset", "fraud_model.pkl"),
               os.path.join(BASE, "..", "fraud_model.pkl")]
_model = None

def _load_model():
    global _model
    if _model is not None:
        return _model or None
    _model = False
    try:
        import joblib
        for p in MODEL_PATHS:
            if os.path.exists(p):
                _model = joblib.load(p)
                break
    except Exception:
        _model = False
    return _model or None

def _model_score(fields):
    """Returns fraud probability 0-1 or None if the model can't be used."""
    m = _load_model()
    if m is None or not hasattr(m, "predict_proba"):
        return None
    text = " ".join(fields.get(f, "") for f in FIELDS)
    try:
        return float(m.predict_proba([text])[0][-1])
    except Exception:
        pass
    try:
        import pandas as pd
        df = pd.DataFrame([{f.lower().replace(" ", "_"): fields.get(f, "") for f in FIELDS}])
        return float(m.predict_proba(df)[0][-1])
    except Exception:
        return None

SCAM_PHRASES = {
    "registration fee": 25, "processing fee": 25, "security deposit": 25, "pay a fee": 25,
    "wire transfer": 25, "western union": 25, "gift card": 25, "bank account details": 20,
    "send money": 25, "investment required": 20, "no experience needed": 12, "no experience required": 12,
    "no interview": 18, "guaranteed income": 18, "earn $": 10, "per day from home": 15,
    "whatsapp": 12, "telegram": 12, "urgent hiring": 10, "limited slots": 10, "act now": 10,
    "immediate joining": 6, "easy money": 18, "unlimited earning": 15, "copy paste": 12,
}
FREE_MAIL = r"[\w.+-]+@(gmail|yahoo|ymail|outlook|hotmail|rediffmail|proton|protonmail|icloud|aol)\.[a-z]+"

def _phrase_re(p):
    """Match a phrase as whole words, so 'act now' does not fire inside 'contact now'."""
    pre = r"(?<!\w)" if p[0].isalnum() else ""
    post = r"(?!\w)" if p[-1].isalnum() else ""
    return re.compile(pre + re.escape(p) + post)

_PHRASE_RES = {p: _phrase_re(p) for p in SCAM_PHRASES}
PAY_RE = re.compile(r"(?P<cur>\$|₹|£|€|\brs\.?|\binr)\s?(?P<amt>\d[\d,]*)\s*(?:/|per|a)\s*(?P<unit>day|daily|week|weekly)")

def _high_pay(blob):
    """True for pay that is unrealistic for daily/weekly work (rupee amounts use higher limits)."""
    for m in PAY_RE.finditer(blob):
        amt = int(m.group("amt").replace(",", "") or 0)
        if m.group("cur").startswith(("₹", "rs", "inr")):
            if amt >= (2000 if m.group("unit").startswith("day") else 10000):
                return True
        elif amt >= 100:
            return True
    return False

def _rule_analysis(f):
    pts, reasons = 0, []
    def add(p, level, msg):
        nonlocal pts
        pts += p; reasons.append((level, msg))

    blob = " ".join(f.values()).lower()
    for phrase, p in SCAM_PHRASES.items():
        if _PHRASE_RES[phrase].search(blob):
            add(p, "high" if p >= 18 else "med", f'Suspicious phrase found: "{phrase}"')
    if re.search(FREE_MAIL, blob):
        add(15, "high", "Contact uses a free email domain (Gmail/Yahoo etc.) instead of a company domain.")
    if len(f.get("Company Profile", "").strip()) < 25:
        add(12, "med", "Company profile is missing or very thin — real employers usually describe themselves.")
    if len(f.get("Job Description", "").split()) < 40:
        add(12, "med", "Job description is very short and vague.")
    if len(f.get("Requirements", "").strip()) < 15:
        add(10, "med", "No clear requirements listed.")
    if not f.get("Benefits", "").strip():
        add(3, "low", "No benefits mentioned.")
    if not f.get("Location", "").strip():
        add(5, "low", "No location specified.")
    if not f.get("Company Name", "").strip():
        add(12, "med", "Company name is missing.")
    desc = f.get("Job Description", "")
    letters = [c for c in desc if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.35:
        add(8, "low", "Excessive ALL-CAPS text, typical of spam postings.")
    if desc.count("!") >= 4:
        add(6, "low", "Too many exclamation marks.")
    if _high_pay(blob):
        add(15, "high", "Unrealistically high pay advertised for daily/weekly work.")
    if not reasons:
        reasons.append(("good", "No common scam indicators found in the provided details."))
    return min(pts, 100), reasons

def analyse(fields):
    rule_score, reasons = _rule_analysis(fields)
    ms = _model_score(fields)
    if ms is None:
        score, source = rule_score, "Rule-based engine"
    else:
        score = round(0.6 * ms * 100 + 0.4 * rule_score)
        source = "ML model + rule engine"
        reasons.insert(0, ("med" if ms > .5 else "good", f"ML model fraud probability: {ms*100:.0f}%"))
    score = int(max(0, min(100, score)))
    if score >= config.RISK_FAKE:         verdict, color = "Likely FAKE", "#B42318"
    elif score >= config.RISK_SUSPICIOUS: verdict, color = "Suspicious", "#B54708"
    else:                                 verdict, color = "Looks Genuine", "#067647"
    return {"score": score, "verdict": verdict, "color": color, "reasons": reasons, "source": source}

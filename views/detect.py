import streamlit as st
import auth, detector
from styles import gauge

SAMPLE = {
    "Job Title": "Data Entry Executive - Work From Home", "Company Name": "Global Online Services",
    "Location": "", "Company Profile": "", "Job Description": "URGENT HIRING!!! Earn $500 per day from home. No experience needed. "
    "Pay a small registration fee to start. Contact us on WhatsApp or hr.globalservices@gmail.com",
    "Requirements": "", "Benefits": "", "Industry": "Online Services", "Job Function": "Data Entry",
}

def render(user):
    st.markdown('<div class="hero"><h1>Job Fraud Detector</h1><p>Enter the posting details below</p></div>', unsafe_allow_html=True)
    if st.button("Try a sample scam posting"):
        st.session_state.sample = SAMPLE
    s = st.session_state.get("sample", {})
    with st.form("detect"):
        c1, c2, c3 = st.columns(3)
        f = {}
        f["Job Title"] = c1.text_input("Job Title", s.get("Job Title", ""))
        f["Company Name"] = c2.text_input("Company Name", s.get("Company Name", ""))
        f["Location"] = c3.text_input("Location", s.get("Location", ""))
        c4, c5 = st.columns(2)
        f["Industry"] = c4.text_input("Industry", s.get("Industry", ""))
        f["Job Function"] = c5.text_input("Job Function", s.get("Job Function", ""))
        f["Company Profile"] = st.text_area("Company Profile", s.get("Company Profile", ""), height=90)
        f["Job Description"] = st.text_area("Job Description", s.get("Job Description", ""), height=150)
        f["Requirements"] = st.text_area("Requirements", s.get("Requirements", ""), height=90)
        f["Benefits"] = st.text_area("Benefits", s.get("Benefits", ""), height=90)
        go = st.form_submit_button("Analyse posting")
    if not go:
        return
    if not (f["Job Title"] or f["Job Description"]):
        st.warning("Please enter at least a job title or description."); return
    with st.spinner("Analysing..."):
        r = detector.analyse(f)
    auth.add_history(user["id"], "job", f["Job Title"] or "Untitled", r["score"], r["verdict"],
                     {"company": f["Company Name"], "reasons": [m for _, m in r["reasons"]]})
    a, b = st.columns([1, 2])
    with a:
        st.markdown(f'<div class="card">{gauge(r["score"], r["color"])}<p style="text-align:center;margin-top:12px">'
                    f'<span class="badge" style="background:{r["color"]}33;color:{r["color"]}">{r["verdict"]}</span></p>'
                    f'<p style="text-align:center;color:var(--muted);font-size:.8rem">{r["source"]}</p></div>', unsafe_allow_html=True)
    with b:
        st.markdown("#### Why this result?")
        cls = {"high": "r-high", "med": "r-med", "low": "r-low", "good": "r-good"}
        icon = {"high": "🚩", "med": "⚠️", "low": "ℹ️", "good": "✅"}
        for lvl, msg in r["reasons"]:
            st.markdown(f'<div class="reason {cls[lvl]}">{icon[lvl]} {msg}</div>', unsafe_allow_html=True)
        if r["score"] >= 30:
            st.info("Tip: never pay money to get a job, and verify the company on its official website and LinkedIn.")

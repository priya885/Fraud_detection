import streamlit as st
import auth, resume
from styles import gauge

def render(user):
    st.markdown('<div class="hero"><h1>Resume ATS Checker</h1><p>Upload your resume (PDF, DOCX or TXT)</p></div>', unsafe_allow_html=True)
    up = st.file_uploader("Resume", type=["pdf", "docx", "txt"])
    jd = st.text_area("Optional: paste a job description to check keyword match", height=120)
    if not up:
        return
    text = resume.extract_text(up)
    if len(text.strip()) < 50:
        st.error("Couldn't read text from this file. If it's a scanned image PDF, use a text-based version."); return
    r = resume.ats_check(text, jd)
    st.session_state.resume_skills = r["skills"]
    color = "#22c55e" if r["score"] >= 75 else "#f59e0b" if r["score"] >= 50 else "#ef4444"
    if st.button("Save this result to history"):
        auth.add_history(user["id"], "resume", up.name, r["score"], "ATS check", {"skills": r["skills"], "missing": r["missing"]})
        st.success("Saved.")
    a, b = st.columns([1, 2])
    with a:
        st.markdown(f'<div class="card">{gauge(r["score"], color, "ATS score")}'
                    f'<p style="text-align:center;margin-top:12px;color:var(--muted)">{r["words"]} words</p></div>', unsafe_allow_html=True)
        st.markdown("**Skills detected**")
        st.markdown("".join(f'<span class="skill">{s}</span>' for s in r["skills"]) or "None found", unsafe_allow_html=True)
    with b:
        st.markdown("#### Checklist & improvement suggestions")
        for label, ok, pts, tip in r["checks"]:
            cls, ic = ("r-good", "✅") if ok else ("r-high", "❌")
            extra = "" if ok else f"<br><small style='color:var(--muted)'>💡 {tip}</small>"
            st.markdown(f'<div class="reason {cls}">{ic} <b>{label}</b>{extra}</div>', unsafe_allow_html=True)
    st.info("Head to **Job Matches** to see roles that fit this resume.")

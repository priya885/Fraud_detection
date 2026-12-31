import html
import streamlit as st
import resume, jobs

def render(user):
    st.markdown('<div class="hero"><h1>Jobs For Your Resume</h1><p>Matched to the skills in your resume</p></div>', unsafe_allow_html=True)
    skills = st.session_state.get("resume_skills")
    if not skills:
        up = st.file_uploader("Upload resume to find matches", type=["pdf", "docx", "txt"])
        if up:
            skills = resume.extract_skills(resume.extract_text(up))
            st.session_state.resume_skills = skills
    if not skills:
        st.info("Upload a resume here or in the Resume ATS tab."); return
    skills = st.multiselect("Skills (edit to refine)", sorted(resume.SKILLS), default=skills)
    st.markdown("### 🎯 Best-fit roles")
    for j in jobs.recommend(skills):
        have = "".join(f'<span class="skill">{s}</span>' for s in j["have"])
        need = ", ".join(j["need"]) or "—"
        st.markdown(f'<div class="card"><div style="display:flex;justify-content:space-between"><h4>{j["title"]}</h4>'
                    f'<span class="badge b-blue">{j["match"]}% match</span></div><small>{j["mode"]}</small><br>{have}'
                    f'<p style="color:var(--muted);margin-top:8px">Skills to learn: {need}</p></div>', unsafe_allow_html=True)
    st.markdown("### 🌐 Live listings")
    q = st.selectbox("Search by skill", skills or ["python"])
    with st.spinner("Fetching live jobs..."):
        live = jobs.live_jobs(q)
    if not live:
        st.warning("Couldn't fetch live listings right now (check your internet connection).")
    esc = lambda v: html.escape(str(v or ""))
    for j in live:
        url = j["url"] if str(j["url"]).startswith(("http://", "https://")) else "#"
        st.markdown(f'<div class="card job"><a href="{html.escape(url)}" target="_blank" rel="noopener">{esc(j["title"])}</a><br>'
                    f'{esc(j["company"])} · {esc(j["location"])} · {esc(j["type"])}</div>', unsafe_allow_html=True)
    st.caption("Always verify a company before applying — run the posting through the Job Detector.")

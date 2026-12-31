"""Signed-in shell: a sticky horizontal top panel, then the selected page."""
import html
import streamlit as st
import config
from styles import h, SHIELD
from views import detect, ats, jobs_view, history, admin, home, link_check
from views import company_home, company_profile, company_review, verified_companies, scam_reports


def _go(page):
    st.session_state.nav = page


def render():
    user = st.session_state.user
    role = user["role"]
    if role == "company":
        pages = ["Dashboard", "Profile"]
    else:
        pages = ["Home", "Job Detector", "Link Checker", "Resume ATS", "Job Matches"]
        if role == "user":
            pages += ["Companies", "Scam Reports"]
        pages.append("History")
        if role == "admin":
            pages += ["Admin", "Company Review", "Scam Reports"]
    st.session_state.setdefault("nav", pages[0])
    if st.session_state.nav not in pages:
        st.session_state.nav = pages[0]

    with st.container(key="topbar"):
        with st.container(key="topbar-panel"):
            c1, c2, c3 = st.columns([1.25, 7.2, 1.8], vertical_alignment="center")
            c1.markdown(f'<div class="brand">{SHIELD}{config.APP_NAME}</div>', unsafe_allow_html=True)
            with c2:
                with st.container(key="navrow"):
                    for col, p in zip(st.columns(len(pages), gap="small"), pages):
                        on = p == st.session_state.nav
                        col.button(p, key=f"{'navon' if on else 'nav'}_{p.replace(' ', '')}", on_click=_go, args=(p,))
            choice = st.session_state.nav
            with c3:
                a, b = st.columns([1.15, 1.1], vertical_alignment="center")
                a.markdown(f'<div class="userchip"><b>{html.escape(user["username"])}</b>{html.escape(user["role"])}</div>', unsafe_allow_html=True)
                if b.button("Log out", key="logout"):
                    after = {"company": "company_login", "admin": "admin_login"}.get(role, "login")
                    st.session_state.clear(); st.session_state.page = after; st.rerun()
            if choice == "Home":
                st.markdown(home.jump_bar(), unsafe_allow_html=True)

    {"Home": lambda: home.render(user, _go),
     "Job Detector": lambda: detect.render(user),
     "Link Checker": lambda: link_check.render(user),
     "Resume ATS": lambda: ats.render(user),
     "Companies": lambda: verified_companies.render(user),
     "Scam Reports": lambda: scam_reports.render(user),
     "Dashboard": lambda: company_home.render(user),
     "Profile": lambda: company_profile.render(user),
     "Company Review": lambda: company_review.render(user),
     "Job Matches": lambda: jobs_view.render(user),
     "History": lambda: history.render(user),
     "Admin": admin.render}[choice]()

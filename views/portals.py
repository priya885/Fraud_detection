"""Shared header for the three sign-in portals: Job Seeker, Company and Admin."""
import streamlit as st
import config
from styles import SHIELD

PORTALS = [("Job Seeker", "login"), ("Company", "company_login"), ("Admin", "admin_login")]
PORTAL_OF = {"login": "login", "signup": "login", "company_login": "company_login", "company_signup": "company_login", "admin_login": "admin_login"}


def _go(page):
    st.session_state.page = page


def header(active_page):
    """Brand on the left, portal switcher on the right. The current portal is the filled button."""
    active = PORTAL_OF.get(active_page, active_page)
    with st.container(key="portalbar"):
        cols = st.columns([3.4, 1, 1, 1], vertical_alignment="center")
        cols[0].markdown(f'<div class="brand" style="color:var(--ink)">{SHIELD}{config.APP_NAME}</div>', unsafe_allow_html=True)
        for col, (label, page) in zip(cols[1:], PORTALS):
            col.button(label, key=("portalon_" if page == active else "ghost_portal_") + page, on_click=_go, args=(page,))


def go_back():
    st.session_state.page = st.session_state.get("back_page", "login")

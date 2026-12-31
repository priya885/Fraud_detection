import streamlit as st
import auth, config
from views import portals


def render():
    portals.header("login")
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown(f'''<div class="auth-copy"><div class="hero-h">{config.TAGLINE}</div>
            <p class="hero-p">Detect fake job postings, improve your resume and find roles that fit, all in one place.</p>
            <ul><li class="check"><b>Every score comes with reasons</b></li><li class="check"><b>Resume checked the way ATS software reads it</b></li>
            <li class="check"><b>Live listings matched to your skills</b></li></ul></div>'''.replace("\n", " "), unsafe_allow_html=True)
    with right:
        with st.container(key="authbox"):
            st.subheader("Job seeker login")
            with st.form("login"):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                go = st.form_submit_button("Log in")
            if go:
                user, err = auth.login_as(u, p, "user")
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error(err)
            c1, c2 = st.columns(2)
            if c1.button("Create account", key="ghost_signup"):
                st.session_state.page = "signup"; st.rerun()
            if c2.button("Forgot password?", key="ghost_forgot"):
                st.session_state.page = "reset"; st.session_state.back_page = "login"; st.rerun()

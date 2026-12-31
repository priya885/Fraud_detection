import streamlit as st
import auth
from views import portals


def render():
    portals.header("company_login")
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown('''<div class="auth-copy"><div class="hero-h">Show job seekers you are genuine.</div>
            <p class="hero-p">Register your company, let our team verify it, and get listed in the JobShield directory of verified employers.</p>
            <ul><li class="check"><b>Apply once with your registration details</b></li><li class="check"><b>Background verification by our admin team</b></li>
            <li class="check"><b>Verified profile shown to job seekers</b></li></ul></div>'''.replace("\n", " "), unsafe_allow_html=True)
    with right:
        with st.container(key="authbox"):
            st.subheader("Company login")
            with st.form("company_login_form"):
                u = st.text_input("Username")
                p = st.text_input("Password", type="password")
                go = st.form_submit_button("Log in")
            if go:
                user, err = auth.login_as(u, p, "company")
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error(err)
            c1, c2 = st.columns(2)
            if c1.button("Register your company", key="ghost_company_signup"):
                st.session_state.page = "company_signup"; st.rerun()
            if c2.button("Forgot password?", key="ghost_company_forgot"):
                st.session_state.page = "reset"; st.session_state.back_page = "company_login"; st.rerun()

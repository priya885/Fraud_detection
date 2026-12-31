import streamlit as st
import auth
from views import portals

QUESTIONS = ["What is your pet's name?", "What is your favourite teacher's name?", "What city were you born in?", "What is your favourite book?"]


def render():
    portals.header("admin_login")
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        with st.container(key="authbox"):
            if not auth.admin_exists():
                _setup()
            else:
                st.subheader("Admin login")
                st.caption("For the JobShield administrator only.")
                with st.form("admin_login_form"):
                    u = st.text_input("Username")
                    p = st.text_input("Password", type="password")
                    go = st.form_submit_button("Log in")
                if go:
                    user, err = auth.login_as(u, p, "admin")
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error(err)
                if st.button("Forgot password?", key="ghost_admin_forgot"):
                    st.session_state.page = "reset"; st.session_state.back_page = "admin_login"; st.rerun()


def _setup():
    import config
    st.subheader("Set up the admin account")
    st.info("No admin exists yet. Create the administrator account. This form disappears once an admin exists.")
    with st.form("admin_setup"):
        u = st.text_input("Username")
        e = st.text_input("Email")
        p = st.text_input("Password (min 8 characters)", type="password")
        p2 = st.text_input("Confirm password", type="password")
        q = st.selectbox("Security question (for password reset)", QUESTIONS)
        a = st.text_input("Security answer")
        code = st.text_input("Setup code", type="password") if config.ADMIN_SETUP_CODE else ""
        go = st.form_submit_button("Create admin account")
    if go:
        if p != p2:
            st.error("Passwords do not match.")
        else:
            ok, msg = auth.create_first_admin(u, e, p, q, a, code)
            if ok:
                st.success(msg); st.rerun()
            else:
                st.error(msg)

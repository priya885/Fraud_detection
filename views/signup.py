import streamlit as st
import auth

QUESTIONS = ["What is your pet's name?", "What is your favourite teacher's name?",
             "What city were you born in?", "What is your favourite book?"]

def render():
    st.markdown('<div class="hero"><h1>Create your account</h1><p>Join JobShield AI in seconds</p></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        with st.form("signup"):
            u = st.text_input("Username")
            e = st.text_input("Email")
            p = st.text_input("Password (min 6 chars)", type="password")
            p2 = st.text_input("Confirm password", type="password")
            q = st.selectbox("Security question (for password reset)", QUESTIONS)
            a = st.text_input("Security answer")
            go = st.form_submit_button("Sign up")
        if go:
            if p != p2:
                st.error("Passwords do not match.")
            else:
                ok, msg = auth.signup(u, e, p, q, a)
                (st.success if ok else st.error)(msg)
        if st.button("Back to login", key="ghost_back_s"):
            st.session_state.page = "login"; st.rerun()

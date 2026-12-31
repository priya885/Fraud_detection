import streamlit as st
import auth

def render():
    st.markdown('<div class="hero"><h1>Reset password</h1><p>Answer your security question</p></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        u = st.text_input("Username")
        q = auth.get_question(u) if u else None
        if u and not q:
            st.warning("User not found.")
        if q:
            st.info(q)
            with st.form("reset"):
                a = st.text_input("Your answer")
                n = st.text_input("New password", type="password")
                go = st.form_submit_button("Reset password")
            if go:
                ok, msg = auth.reset_password(u, a, n)
                (st.success if ok else st.error)(msg)
        if st.button("Back to login", key="ghost_back_r"):
            st.session_state.page = st.session_state.get("back_page", "login"); st.rerun()

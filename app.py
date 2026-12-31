"""JobShield AI — entry point. Run: streamlit run app.py"""
import streamlit as st
import auth
from styles import inject_css

st.set_page_config(page_title="JobShield AI", page_icon="🛡️", layout="wide")
auth.init_db()
inject_css()

st.session_state.setdefault("user", None)
st.session_state.setdefault("page", "login")

if st.session_state.user:
    from views import dashboard
    dashboard.render()
else:
    page = st.session_state.page
    if page == "signup":
        from views import signup as view
    elif page == "reset":
        from views import reset as view
    elif page == "company_login":
        from views import company_login as view
    elif page == "company_signup":
        from views import company_signup as view
    elif page == "admin_login":
        from views import admin_login as view
    else:
        from views import login as view
    view.render()

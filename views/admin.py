import streamlit as st
import pandas as pd
import auth
from styles import card, show_df

def render():
    st.markdown('<div class="hero"><h1>Admin Dashboard</h1></div>', unsafe_allow_html=True)
    s = auth.admin_stats()
    for col, (k, lab) in zip(st.columns(5), [("users", "Users"), ("scans", "Job scans"), ("fake", "Flagged risky"), ("resumes", "Resumes"), ("messages", "Messages")]):
        with col:
            card(f'<div class="metric">{s[k]}</div><div class="metric-label">{lab}</div>')
    users = auth.all_users()
    show_df(pd.DataFrame(users))
    me = st.session_state.user["id"]
    opts = {f'{u["username"]} (#{u["id"]})': u["id"] for u in users if u["id"] != me}
    if opts:
        pick = st.selectbox("Remove a user", list(opts))
        if st.button("Delete user"):
            auth.delete_user(opts[pick]); st.success("User removed."); st.rerun()

    st.markdown("### Contact messages")
    msgs = auth.all_messages()
    if msgs:
        show_df(pd.DataFrame(msgs))
    else:
        st.info("No messages yet. Messages sent from the Home page contact form appear here.")

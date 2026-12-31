import streamlit as st
import pandas as pd
import auth
from styles import show_df

def render(user):
    st.markdown('<div class="hero"><h1>Your History</h1></div>', unsafe_allow_html=True)
    h = auth.get_history(user["id"])
    if not h:
        st.info("Nothing here yet — scan a job or check a resume."); return
    df = pd.DataFrame(h)[["created_at", "kind", "title", "score", "verdict"]]
    df.columns = ["When", "Type", "Title", "Score", "Verdict"]
    st.line_chart(df.sort_values("When").set_index("When")["Score"])
    show_df(df)

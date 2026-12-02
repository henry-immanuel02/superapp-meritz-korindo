import streamlit as st

def executive_style():
    st.markdown('''<style>
    .stApp {background:#f3f6fa;color:#14243a;}
    [data-testid="stSidebar"] {background:#14243a;}
    [data-testid="stSidebar"] * {color:#e6edf7 !important;}
    [data-testid="stSidebar"] button {background:#253c58;border:1px solid #526780;}
    .block-container {max-width:1500px;padding-top:2.5rem;}
    h1,h2,h3 {color:#14243a !important;letter-spacing:-.025em;}
    [data-testid="stMetric"] {background:white;border:1px solid #dce4ef;border-top:3px solid #217f82;border-radius:10px;padding:18px;box-shadow:0 3px 12px #14243a0a;}
    [data-testid="stForm"] {background:white;border:1px solid #dce4ef;border-radius:12px;padding:22px;}
    .stButton button,.stDownloadButton button {border-radius:7px;font-weight:600;}
    div[data-testid="stDataFrame"] {border:1px solid #dce4ef;border-radius:8px;overflow:hidden;}
    .exec-banner {background:linear-gradient(110deg,#14243a,#254c65);color:white;border-radius:12px;padding:24px 30px;margin-bottom:20px;}
    .exec-banner b {font-size:24px;display:block;letter-spacing:-.4px;}
    .exec-banner span {font-size:13px;color:#c5d7e8;}
    </style>''',unsafe_allow_html=True)

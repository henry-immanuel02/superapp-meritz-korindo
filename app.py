import streamlit as st
st.set_page_config(page_title='Actuarial Dashboards', page_icon='📊', layout='wide')
from auth import require_login
require_login()
st.title('Actuarial Dashboards')
st.caption('Actuarial Data Management & Analytics')
st.page_link('pages/1_Reconcile_Earned_Premium.py', label='Reconcile – Earned Premium', icon='📊')

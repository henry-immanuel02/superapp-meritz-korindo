import hmac
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def require_login():
    if st.session_state.get('authenticated', False):
        if st.sidebar.button('Logout', key='logout'):
            st.session_state.clear()
            st.rerun()
        return

    st.markdown('<style>[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {display:none !important;}</style>', unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1.5, 1])
    with center:
        st.title('Actuarial Dashboards')
        st.caption('Actuarial Data Management & Analytics')
        try:
            expected_user = str(st.secrets['auth']['username'])
            expected_password = str(st.secrets['auth']['password'])
        except (KeyError, FileNotFoundError, StreamlitSecretNotFoundError):
            st.error('Login configuration missing. Configure [auth] in Streamlit Secrets.')
            st.stop()
        with st.form('login'):
            st.subheader('Welcome Back')
            username = st.text_input('Username')
            password = st.text_input('Password', type='password')
            submitted = st.form_submit_button('Sign In', use_container_width=True)
        if submitted:
            user_ok = hmac.compare_digest(username.encode(), expected_user.encode())
            password_ok = hmac.compare_digest(password.encode(), expected_password.encode())
            if user_ok and password_ok:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error('Invalid username or password.')
        st.caption('Authorized personnel only · Internal Use Only')
    st.stop()

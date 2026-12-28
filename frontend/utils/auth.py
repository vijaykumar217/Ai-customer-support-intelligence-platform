
import streamlit as st

from frontend.utils.api_client import APIClient


def initialize_auth():
    if "api" not in st.session_state:
        st.session_state.api = APIClient()

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if "user" not in st.session_state:
        st.session_state.user = None


def login_user(email, password):
    result = st.session_state.api.login(email, password)

    st.session_state.api.set_token(result["access_token"])
    st.session_state.user = result["user"]
    st.session_state.authenticated = True


def logout_user():
    st.session_state.api.clear_token()
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.selected_ticket = None
    st.session_state.selected_conversation = None
    st.session_state.chat_history = []

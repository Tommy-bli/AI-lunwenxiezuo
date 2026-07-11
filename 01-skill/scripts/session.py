"""Streamlit session state 统一管理。"""
import streamlit as st

DEFAULTS = {
    "current_paper_id": None,
    "current_step": "select",
    "framework_text": "",
    "discipline": "general",
}


def init_session():
    for key, default in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def get(key: str):
    return st.session_state.get(key, DEFAULTS.get(key))


def set_(key: str, value):
    st.session_state[key] = value

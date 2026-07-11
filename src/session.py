"""Streamlit session state 统一管理。"""
import streamlit as st

DEFAULTS = {
    "current_paper_id": None,
    "current_step": "select",       # select | input | framework | write_refine | export
    "framework_text": "",            # 缓存的 AI 框架生成文本
    "discipline": "general",         # 当前选择的学科
    "section_iteration": 0,          # 当前章节的润色轮次（每个章节独立重置）
    "current_section_idx": 0,        # 当前选中的章节索引
}


def init_session():
    """初始化所有 session state 键。"""
    for key, default in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def get(key: str):
    """读取 session state 值。"""
    return st.session_state.get(key, DEFAULTS.get(key))


def set_(key: str, value):
    """写入 session state 值。"""
    st.session_state[key] = value

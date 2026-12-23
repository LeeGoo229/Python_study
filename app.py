"""Code Study — Python, SQL, 통계학 공부실 및 실습실 (v3.0)."""
import streamlit as st

from modules.platform_ui import render_platform

st.set_page_config(
    page_title="Code Study — Python · SQL · 통계학",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)

render_platform()

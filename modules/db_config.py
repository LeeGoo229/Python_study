"""Server-side PostgreSQL settings shared by the account and practice modules."""

import os

import streamlit as st


def get_database_setting(name: str) -> str | None:
    value = os.environ.get(f"CODESTUDY_{name.upper()}")
    if value:
        return value
    try:
        value = st.secrets["postgres"][name]
    except (KeyError, FileNotFoundError, RuntimeError):
        return None
    return value if isinstance(value, str) and value else None


def get_database_dsn(kind: str) -> str | None:
    if kind not in ("auth", "practice"):
        raise ValueError("지원하지 않는 데이터베이스 유형입니다.")
    return get_database_setting(f"{kind}_dsn")

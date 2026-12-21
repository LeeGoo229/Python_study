"""Streamlit sidebar and admin panel for AccountStore. Authorization stays in the store."""

import secrets

import streamlit as st

from modules.account_store import AccountError, AccountStore
from modules.db_config import get_database_dsn, get_database_setting

_KEY = "codestudy_account_username"


@st.cache_resource(show_spinner=False)
def _get_store(dsn: str, admin_username: str | None, admin_password: str | None) -> AccountStore | None:
    store = AccountStore(dsn)
    try:
        store.initialize(admin_username, admin_password)
    except AccountError:
        return None
    return store


def _run(action, success: str | None = None):
    try:
        result = action()
    except AccountError as exc:
        st.error(str(exc))
        return None
    if success:
        st.success(success)
    return True if result is None else result


def render_account_sidebar() -> tuple[AccountStore | None, dict | None]:
    """Render login UI; return (store, user). store is None for guest fallback."""
    dsn = get_database_dsn("auth")
    store = _get_store(dsn, get_database_setting("admin_username"),
                       get_database_setting("admin_password")) if dsn else None
    with st.sidebar:
        if store is None:
            st.caption("게스트 모드: 학습 기록이 서버에 저장되지 않습니다.")
            return None, None
        user = None
        if st.session_state.get(_KEY):
            try:  # re-read every run so deactivation and resets apply immediately
                user = store.get_user(st.session_state[_KEY])
            except AccountError:
                st.error("계정 상태를 확인할 수 없습니다.")
            if not user or not user["active"]:
                st.session_state.pop(_KEY, None)
                user = None
        if user is None:
            _render_login(store)
            return store, None
        st.write(f"**{user['username']}**" + (" (관리자)" if user["is_admin"] else ""))
        if st.button("로그아웃"):
            st.session_state.pop(_KEY, None)
            st.rerun()
        with st.expander("비밀번호 변경", expanded=user["must_change_password"]):
            if user["must_change_password"]:
                st.warning("관리자가 비밀번호를 초기화했습니다. 새 비밀번호로 변경해 주세요.")
            with st.form("change_password", clear_on_submit=True):
                old, new = (st.text_input("현재 비밀번호", type="password"),
                            st.text_input("새 비밀번호", type="password"))
                if st.form_submit_button("변경") and _run(
                        lambda: store.change_password(user["username"], old, new), "비밀번호를 변경했습니다."):
                    st.rerun()
        return store, user


def _render_login(store: AccountStore) -> None:
    login, signup = st.tabs(["로그인", "가입"])
    with login, st.form("login"):
        name, password = st.text_input("아이디"), st.text_input("비밀번호", type="password")
        if st.form_submit_button("로그인"):
            user = _run(lambda: store.authenticate(name, password) or False)
            if user:
                st.session_state[_KEY] = user["username"]
                st.rerun()
            elif user is False:
                st.error("아이디 또는 비밀번호가 올바르지 않습니다.")
    with signup, st.form("signup", clear_on_submit=True):
        name, password = st.text_input("아이디", key="su_name"), st.text_input("비밀번호", type="password", key="su_pw")
        if st.form_submit_button("가입"):
            _run(lambda: store.register(name, password), "가입했습니다. 로그인해 주세요.")


def render_admin_panel(store: AccountStore, user: dict, totals: dict[str, int]) -> None:
    """Admin-only dashboard; totals maps subject -> number of units/rooms to complete."""
    if not user or not user.get("is_admin"):
        return
    st.subheader("관리자: 학습자 관리")
    try:
        users = store.admin_list_users(user["username"])
    except AccountError as exc:
        st.error(str(exc))
        return
    if not users:
        st.info("가입한 학습자가 없습니다.")
        return
    names = [u["username"] for u in users]
    st.dataframe([{"아이디": u["username"], "활성": u["active"], "비밀번호 변경 대기": u["must_change_password"]}
                  for u in users], hide_index=True, width="stretch")
    target = st.selectbox("학습자 선택", names)
    try:
        details = store.admin_get_details(user["username"], target)
    except AccountError as exc:
        st.error(str(exc))
        return
    done = {}
    for (subject, _unit, _room), completed in details["progress"].items():
        done[subject] = done.get(subject, 0) + bool(completed)
    st.dataframe([{"과목": s, "완료": done.get(s, 0), "전체": total,
                   "진도율": f"{done.get(s, 0) / total:.0%}" if total else "0%"}
                  for s, total in totals.items()], hide_index=True, width="stretch")
    st.dataframe(details["quiz_history"], hide_index=True, width="stretch")
    active = details["user"]["active"]
    if st.button("계정 비활성화" if active else "계정 활성화"):
        if _run(lambda: store.admin_set_active(user["username"], target, not active)):
            st.rerun()
    if st.button("비밀번호 초기화"):
        temp = secrets.token_urlsafe(12)
        if _run(lambda: store.admin_reset_password(user["username"], target, temp)):
            # Shown once; the learner must change it at next login.
            st.success(f"임시 비밀번호(한 번만 표시): {temp}")

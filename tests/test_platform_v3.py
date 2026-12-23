"""v3 study/practice, learner persistence and real PostgreSQL UI integration."""
import os
from pathlib import Path
from uuid import uuid4

import pytest
from streamlit.testing.v1 import AppTest

from modules.account_store import AccountStore
from modules.notebook_loader import get_curriculum_by_version
from modules.python_execution import collect_files
from modules.sql_runner import SQL_CURRICULUM

APP = Path(__file__).resolve().parent.parent / "app.py"


def _subject(at, value):
    next(s for s in at.get("segmented_control") if s.label == "과목 선택").set_value(value).run()
    assert not at.exception


def _select(at, label, value):
    next(s for s in at.sidebar.selectbox if s.label == label).set_value(value).run()
    assert not at.exception


def _room(at, value):
    next(r for r in at.radio if r.label == "학습 공간").set_value(value).run()
    assert not at.exception


def test_v3_guest_rooms_and_data_payload(monkeypatch):
    monkeypatch.delenv("CODESTUDY_AUTH_DSN", raising=False)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert not any("버전" in s.label for s in at.sidebar.selectbox)
    assert not any("Statistics" in s for s in next(s for s in at.sidebar.selectbox if s.label == "대단원 선택").options)
    _subject(at, "statistics")
    _select(at, "소단원 선택", "stat_2")
    next(c for c in at.sidebar.checkbox if "학습 완료" in c.label).check().run()
    _room(at, "practice")
    assert next(s for s in at.sidebar.selectbox if s.label == "소단원 선택").value == "stat_2"
    assert not next(c for c in at.sidebar.checkbox if "학습 완료" in c.label).value
    _subject(at, "sql")
    _select(at, "소단원 선택", "sql_1")
    _room(at, "practice")
    next(r for r in at.radio if r.label == "SQL 실행 엔진").set_value("PostgreSQL").run()
    assert any("로그인 후" in i.value for i in at.info)
    _subject(at, "statistics")
    _room(at, "study")
    assert next(s for s in at.sidebar.selectbox if s.label == "소단원 선택").value == "stat_2"
    assert next(c for c in at.sidebar.checkbox if "학습 완료" in c.label).value
    for category in get_curriculum_by_version("v3.0"):
        for unit in category["units"]:
            if unit.get("data_dir"):
                collect_files(str(unit["data_dir"]))


def _login(at, username, password):
    next(t for t in at.text_input if t.label == "아이디" and t.key != "su_name").set_value(username)
    next(t for t in at.text_input if t.label == "비밀번호" and t.key != "su_pw").set_value(password)
    next(b for b in at.button if b.label == "로그인").click().run()
    assert not at.exception
    assert any(b.label == "로그아웃" for b in at.button)


def test_v3_persistent_learning_and_postgres_ui(monkeypatch):
    auth = os.environ.get("TEST_CODESTUDY_AUTH_DSN")
    practice = os.environ.get("TEST_CODESTUDY_PRACTICE_DSN")
    if not auth or not practice:
        pytest.skip("별도 테스트 PostgreSQL DSN이 필요합니다.")
    monkeypatch.setenv("CODESTUDY_AUTH_DSN", auth)
    monkeypatch.setenv("CODESTUDY_PRACTICE_DSN", practice)
    monkeypatch.delenv("CODESTUDY_ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("CODESTUDY_ADMIN_PASSWORD", raising=False)
    user, password = "ui_" + uuid4().hex[:10], "Pass!" + uuid4().hex
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    at.text_input(key="su_name").set_value(user)
    at.text_input(key="su_pw").set_value(password)
    next(b for b in at.button if b.label == "가입").click().run()
    assert not at.exception
    _login(at, user, password)
    _subject(at, "statistics")
    _select(at, "소단원 선택", "stat_2")
    next(c for c in at.sidebar.checkbox if "학습 완료" in c.label).check().run()
    _room(at, "practice")
    next(c for c in at.sidebar.checkbox if "학습 완료" in c.label).check().run()
    assert AccountStore(auth).get_progress(user)[("statistics", "stat_2", "study")]
    assert AccountStore(auth).get_progress(user)[("statistics", "stat_2", "practice")]
    draw = next(b for b in at.button if b.key and b.key.startswith("draw_quiz_unit_"))
    scope = draw.key.removeprefix("draw_quiz_")
    draw.click().run()
    question = at.session_state["quiz_drawn"][scope][0]
    input_key = f"quiz_input_{scope}_{question['id']}"
    if question["type"] == "ox":
        at.radio(key=input_key).set_value(question["answers"][0]).run()
    else:
        at.text_input(key=input_key).set_value(question["answers"][0]).run()
    at.button(key=f"grade_all_{scope}").click().run()
    history = AccountStore(auth).get_quiz_history(user)
    assert any(row["subject"] == "statistics" and row["correct"] == 1 and row["total"] == 5 for row in history)
    fresh = AppTest.from_file(str(APP), default_timeout=30).run()
    _login(fresh, user, password)
    _subject(fresh, "statistics")
    assert next(s for s in fresh.sidebar.selectbox if s.label == "소단원 선택").value == "stat_2"
    assert next(r for r in fresh.radio if r.label == "학습 공간").value == "practice"
    assert next(c for c in fresh.sidebar.checkbox if "학습 완료" in c.label).value
    _subject(fresh, "sql")
    _select(fresh, "소단원 선택", "sql_1")
    _room(fresh, "practice")
    next(r for r in fresh.radio if r.label == "SQL 실행 엔진").set_value("PostgreSQL").run()
    next(t for t in fresh.text_area if t.label == "SQL 쿼리 작성:").set_value(SQL_CURRICULUM[0]["solution"]).run()
    next(b for b in fresh.button if b.label == "▶ SQL 실행").click().run()
    assert not fresh.exception
    assert any("조회 성공" in s.value for s in fresh.success)
    next(b for b in fresh.button if b.label == "로그아웃").click().run()
    assert not fresh.exception
    assert not fresh.session_state.get("learning_sql_engines", {})

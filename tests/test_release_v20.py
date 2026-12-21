"""v2.0 신규 교재, 퀴즈, 웹 코드 실행기와 SQL 실습 검증."""

from collections import Counter
from pathlib import Path
import sys

import nbformat
import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modules.notebook_loader import (
    get_curriculum_by_version,
    get_default_version_id,
    get_release_versions,
    load_practice_and_answers,
    load_theory_content,
)
from modules.python_runner import run_python_code
from modules.quiz_manager import QUIZ_BANK, get_quizzes
from modules.sql_runner import SQLEngine, SQL_CURRICULUM


def test_release_v20_units_and_quizzes():
    assert get_default_version_id() == "v3.0"
    latest = next(v for v in get_release_versions() if v["id"] == "v2.0")
    new_keys = set(latest["added_units"])
    assert new_keys
    old_keys = {u["key"] for c in get_curriculum_by_version("v1.9") for u in c["units"]}
    categories = get_curriculum_by_version("v2.0")
    units = {u["key"]: (c["id"], u) for c in categories for u in c["units"]}
    assert set(units) == old_keys | new_keys
    assert old_keys.isdisjoint(new_keys)
    assert len(QUIZ_BANK) == 750 + 5 * len(new_keys)

    for key in sorted(new_keys):
        category, unit = units[key]
        for role in ("theory", "practice", "answer"):
            nbformat.validate(nbformat.read(unit[role], as_version=4))
        assert load_theory_content(unit).strip()
        bundle = load_practice_and_answers(unit)
        assert len(bundle["questions"]) >= 3, key
        for question in bundle["questions"]:
            assert question["solution_code"].strip(), (key, question["title"])
            result = run_python_code(question["solution_code"], bundle["setup_code"], bundle["data_dir"])
            assert result["success"], (key, question["title"], result["error"])
        exact = [q for q in get_quizzes(category_id=category, unit_key=key, version_id="v2.0") if key in q["unit_keys"]]
        assert len(exact) == 5, key
        assert Counter(q["difficulty"] for q in exact) == {"easy": 2, "medium": 2, "hard": 1}
        assert all(key not in q["unit_keys"] for q in get_quizzes(version_id="v1.9"))


@pytest.mark.parametrize("backend", ["duckdb", "sqlite"])
def test_sql_all_ten_solutions(backend):
    engine = SQLEngine(backend)
    try:
        assert len(SQL_CURRICULUM) == 10
        results = {}
        for question in SQL_CURRICULUM:
            result = engine.run_query(question["solution"])
            assert result["success"], (backend, question["id"], result["error"])
            results[question["id"]] = result["df"]
        assert results["sql_9"].iloc[0].tolist() == [11, 11, 11]
        assert results["sql_10"]["sales_rank"].le(2).all()
    finally:
        engine.conn.close()


def test_apptest_new_units_and_sql_navigation():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert not any("버전" in s.label for s in app.sidebar.selectbox)
    latest = next(v for v in get_release_versions() if v["id"] == "v2.0")
    for category in get_curriculum_by_version("v2.0"):
        new_units = [u for u in category["units"] if u["key"] in latest["added_units"]]
        if not new_units:
            continue
        next(s for s in app.sidebar.selectbox if s.label == "대단원 선택").set_value(category["id"]).run()
        for unit in new_units:
            next(s for s in app.sidebar.selectbox if s.label == "소단원 선택").set_value(unit["key"]).run()
            assert not app.exception, unit["key"]
            assert len(app.tabs) == 2
            assert any(b.key and b.key.startswith("draw_quiz_unit_") for b in app.button)
    next(s for s in app.get("segmented_control") if s.label == "과목 선택").set_value("sql").run()
    assert not app.exception
    sql_select = next(s for s in app.sidebar.selectbox if s.label == "소단원 선택")
    assert len(sql_select.options) == 11  # 10 실습 단원과 PostgreSQL 치트시트
    sql_select.set_value(SQL_CURRICULUM[-1]["id"]).run()
    next(r for r in app.radio if r.label == "학습 공간").set_value("practice").run()
    next(t for t in app.text_area if t.label == "SQL 쿼리 작성:").set_value(SQL_CURRICULUM[-1]["solution"]).run()
    next(b for b in app.button if b.label == "▶ SQL 실행").click().run()
    assert not app.exception
    assert any("조회 성공" in s.value for s in app.success)

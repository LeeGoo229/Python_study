"""Code Study study/practice navigation, learning progress and lesson UI."""
from pathlib import Path
from uuid import uuid4

import pandas as pd
import streamlit as st

from modules.account_store import AccountError
from modules.account_ui import render_account_sidebar, render_admin_panel
from modules.db_config import get_database_dsn
from modules.diff_viewer import generate_diff_html
from modules.notebook_loader import (
    BASE_DIR, get_default_version_id, get_curriculum_by_version,
    load_cheat_sheet_sections, load_theory_content, load_practice_and_answers,
)
from modules.postgres_runner import PostgresEngine
from modules.python_execution import run_learner_code
from modules.quiz_manager import (
    DEFAULT_QUIZ_SAMPLE_SIZE, DIFFICULTY_OPTIONS, DIFFICULTY_LABELS,
    QUIZ_TYPE_LABELS, get_quizzes, sample_quizzes, grade_answer, calculate_quiz_summary,
)
from modules.sql_runner import SQLEngine, SQL_CURRICULUM
from modules.sql_study import SQL_STUDY_CONTENT


SUBJECTS = {"python": "🐍 Python", "sql": "🗄️ SQL", "statistics": "📐 통계학"}
ROOMS = {"study": "📖 공부실", "practice": "✍️ 실습실"}
SQL_GUIDE = BASE_DIR / "Study_SQL" / "Reference_CheatSheet" / "PostgreSQL_Cheat_Sheet"


def subject_categories():
    categories = get_curriculum_by_version(get_default_version_id())
    sql_units = [{"key": "sql_cheatsheet", "title": "PostgreSQL 쿼리 치트시트", "type": "html_md",
                  "md_path": SQL_GUIDE.with_suffix(".md"), "html_path": SQL_GUIDE.with_suffix(".html")}]
    sql_units += [{"key": q["id"], "title": q["title"], "sql": q} for q in SQL_CURRICULUM]
    return {
        "python": [c for c in categories if c["id"] != "statistics"],
        "statistics": [c for c in categories if c["id"] == "statistics"],
        "sql": [{"id": "sql", "name": "🗄️ PostgreSQL 및 SQL 쿼리", "units": sql_units}],
    }


def progress_keys(categories, subject):
    return {(subject, u["key"], room) for c in categories for u in c["units"]
            for room in ROOMS if room == "study" or u.get("type") != "html_md"}


class LearningState:
    def __init__(self, store, user):
        self.store = store if user else None
        self.username = user["username"] if user else None
        self.identity = f"account_{self.username}" if self.username else "__guest__"
        self.available = True
        guest = st.session_state.setdefault("guest_learning", {"progress": {}, "locations": {}})
        if not self.store:
            self.progress, self.locations = guest["progress"], guest["locations"]
        else:
            try:
                self.progress = store.get_progress(self.username)
                self.locations = store.get_last_locations(self.username)
            except AccountError:
                self.available = False
                self.progress, self.locations = {}, {}
                st.warning("학습 기록을 불러오지 못했습니다. 연결을 확인한 후 다시 시도해 주세요.")

    def set_location(self, subject, unit, room):
        value = {"unit_key": unit, "room": room}
        if self.locations.get(subject) == value or not self.available:
            return
        try:
            if self.store:
                self.store.set_last_location(self.username, subject, unit, room)
            self.locations[subject] = value
        except AccountError:
            st.warning("마지막 학습 위치를 저장하지 못했습니다.")

    def set_complete(self, key, completed):
        if self.progress.get(key, False) == completed or not self.available:
            return
        try:
            if self.store:
                self.store.set_progress(self.username, *key, completed)
            self.progress[key] = completed
        except AccountError:
            st.error("진도 저장에 실패했습니다. 다시 시도해 주세요.")

    def save_quiz(self, attempt, subject, unit, correct, total):
        if self.store and self.available:
            try:
                self.store.save_quiz_attempt(self.username, attempt, subject, unit, correct, total)
            except AccountError:
                st.warning("퀴즈 결과를 저장하지 못했습니다.")


def select_lesson(subject, categories, state):
    last = state.locations.get(subject, {})
    last_unit = last.get("unit_key")
    category_ids = [c["id"] for c in categories]
    last_cat = next((c["id"] for c in categories if any(u["key"] == last_unit for u in c["units"])), category_ids[0])
    scope = f"{state.identity}_{subject}"
    with st.sidebar:
        st.header(f"{SUBJECTS[subject]} 학습")
        cat_id = st.selectbox("대단원 선택", category_ids, index=category_ids.index(last_cat),
                              format_func=lambda key: next(c["name"] for c in categories if c["id"] == key),
                              key=f"cat_select_{scope}")
        category = next(c for c in categories if c["id"] == cat_id)
        unit_keys = [u["key"] for u in category["units"]]
        selected = st.selectbox("소단원 선택", unit_keys, index=unit_keys.index(last_unit) if last_unit in unit_keys else 0,
                                format_func=lambda key: next(u["title"] for u in category["units"] if u["key"] == key),
                                key=f"unit_select_{scope}_{cat_id}")
        unit = next(u for u in category["units"] if u["key"] == selected)
    room_options = list(ROOMS)
    room = st.radio("학습 공간", room_options, index=room_options.index(last.get("room", "study")) if last.get("room") in room_options else 0,
                    horizontal=True, format_func=ROOMS.get, key=f"room_{scope}")
    state.set_location(subject, selected, room)
    with st.sidebar:
        key = (subject, selected, room)
        keys = progress_keys(categories, subject)
        if key in keys:
            widget_key = f"done_{scope}_{selected}_{room}"
            # 콜백은 실제 학습자의 변경에만 저장하며, 다른 세션의 최신 진도를 덮어쓰지 않는다.
            st.session_state[widget_key] = state.progress.get(key, False)
            st.checkbox(f"{ROOMS[room]} 학습 완료", key=widget_key, disabled=not state.available,
                        on_change=lambda: state.set_complete(key, st.session_state[widget_key]))
        done = sum(state.progress.get(k, False) for k in keys)
        st.caption(f"학습 진도율 {done}/{len(keys)} ({done / len(keys):.0%})")
        st.progress(done / len(keys))
    return category, unit, room


def render_cheatsheet(unit, scope):
    md = unit["md_path"]
    html = unit["html_path"]
    pdf = md.with_suffix(".pdf")
    if not md.is_file():
        st.warning("치트시트 파일을 찾을 수 없습니다.")
        return
    cols = st.columns(3)
    for col, path, mime in zip(cols, (md, html, pdf), ("text/markdown", "text/html", "application/pdf")):
        if path.is_file():
            col.download_button(f"{path.suffix[1:].upper()} 다운로드", path.read_bytes(), path.name, mime,
                                key=f"download_{scope}_{path.suffix}", on_click="ignore", width="stretch")
    if html.is_file():
        view_format = st.radio("치트시트 표시 형식", ["Markdown", "HTML"], horizontal=True, key=f"cheat_format_{scope}")
        if view_format == "HTML":
            st.iframe(html.read_text(encoding="utf-8"), height=750)
            return
    if unit["key"] == "cheatsheet_guide":
        sections = load_cheat_sheet_sections(md)
        if not sections:
            st.warning("치트시트 내용을 불러올 수 없습니다.")
            return
        selected = st.selectbox("치트시트 주제", list(sections), key=f"cheat_section_{scope}")
        st.markdown(sections[selected], unsafe_allow_html=True)
    else:
        st.markdown(md.read_text(encoding="utf-8"))


def _quiz_input(q, key):
    if q["type"] == "ox":
        value = st.radio("정답 선택 (O / X):", ["선택 안 함", "O", "X"], horizontal=True, key=key)
        return "" if value == "선택 안 함" else value
    return st.text_input("정답 입력:", key=key, placeholder="정답을 입력하세요")


def _reset_quiz(questions, scope):
    st.session_state["quiz_results"].pop(scope, None)
    for q in questions:
        st.session_state[f"quiz_input_{scope}_{q['id']}"] = "선택 안 함" if q["type"] == "ox" else ""
        st.session_state[f"quiz_hint_{scope}_{q['id']}"] = False


def render_quiz_section(pool, scope, state, subject, unit_key=None):
    if not pool:
        st.info("선택 조건에 해당하는 퀴즈 문항이 없습니다.")
        return
    drawn = st.session_state.setdefault("quiz_drawn", {})
    attempts = st.session_state.setdefault("quiz_attempts", {})
    results = st.session_state.setdefault("quiz_results", {})
    questions = drawn.get(scope)
    st.caption(f"문항 풀 {len(pool)}개 · 최대 {DEFAULT_QUIZ_SAMPLE_SIZE}문제 출제")
    if st.button("🎲 다시 출제하기 (새 5문제)" if questions else "🎯 출제하기 (5문제)", type="primary", key=f"draw_quiz_{scope}"):
        previous = [q["id"] for q in questions] if questions else None
        if questions:
            _reset_quiz(questions, scope)
        drawn[scope] = sample_quizzes(pool, unit_key=unit_key, exclude_ids=previous)
        attempts[scope] = uuid4().hex
        st.rerun()
    if not questions:
        return
    if scope not in attempts:
        attempts[scope] = uuid4().hex
    scope_results = results.setdefault(scope, {})
    summary_container = st.container()
    left, right = st.columns(2)
    grade_all = left.button("✅ 전체 채점하기", key=f"grade_all_{scope}")
    if right.button("🔄 다시 풀기", key=f"reset_all_{scope}"):
        _reset_quiz(questions, scope)
        attempts[scope] = uuid4().hex
        st.rerun()
    graded = False
    for i, q in enumerate(questions, 1):
        qid = q["id"]
        st.markdown(f"**Q{i}. [{QUIZ_TYPE_LABELS[q['type']]}] [{DIFFICULTY_LABELS[q['difficulty']]}]** · {q['category_label']}")
        st.markdown(q["question"])
        if st.toggle("💡 힌트 보기", key=f"quiz_hint_{scope}_{qid}") and q.get("hint"):
            st.info(f"힌트: {q['hint']}")
        value = _quiz_input(q, f"quiz_input_{scope}_{qid}")
        if qid in scope_results and scope_results[qid].get("submitted_answer") != value:
            scope_results.pop(qid)
        if st.button("채점하기", key=f"quiz_check_{scope}_{qid}") or grade_all:
            res = grade_answer(q, value)
            scope_results[qid] = {**res, "submitted_answer": value}
            graded = True
        res = scope_results.get(qid)
        if res:
            if res["is_empty"]:
                st.warning("답안을 입력한 뒤 채점해 주세요.")
            elif res["is_correct"]:
                st.success(f"정답입니다! 🎉\n\n**해설:** {res['explanation']}")
            else:
                st.error(f"아쉽습니다. 정답 예시: `{res['accepted_answers'][0]}`")
                st.info(f"**해설:** {res['explanation']}")
        st.divider()
    summary = calculate_quiz_summary(questions, scope_results)
    if graded and (grade_all or summary["answered"] == summary["total"]):
        state.save_quiz(attempts[scope], subject, unit_key or "global", summary["correct"], summary["total"])
    with summary_container:
        a, b, c = st.columns(3)
        a.metric("총 문항", f"{summary['total']}문항")
        b.metric("현재 점수", f"{summary['correct']} / {summary['total']}")
        c.metric("정답률", f"{summary['accuracy']:.1f}%")
        st.progress(summary["correct"] / summary["total"])


def unit_quiz(category, unit, state, subject):
    key = unit["key"]
    scope = f"unit_{state.identity}_{subject}_{key}"
    difficulty = st.selectbox("난이도 선택", list(DIFFICULTY_OPTIONS), format_func=DIFFICULTY_OPTIONS.get, key=f"unit_quiz_diff_{scope}")
    pool = get_quizzes(category_id=category["id"], unit_key=key, version_id=get_default_version_id(),
                       include_sql=subject == "sql", difficulty=difficulty)
    render_quiz_section(pool, f"{scope}_{difficulty}", state, subject, key)


def _editor(scope, starter, label):
    drafts = st.session_state.setdefault("user_codes", {})
    editor_key = f"editor_{scope}"
    if editor_key not in st.session_state:
        st.session_state[editor_key] = drafts.get(scope, starter)
    value = st.text_area(label, height=200, key=editor_key)
    drafts[scope] = value
    def reset():
        drafts[scope] = starter
        st.session_state[editor_key] = starter
    st.button("↺ 초기화", key=f"reset_{scope}", on_click=reset)
    return value


def render_notebook_study(unit):
    st.markdown(load_theory_content(unit))
    if unit.get("data_dir") and Path(unit["data_dir"]).is_dir():
        with st.expander("제공 실습 데이터셋"):
            for f in sorted(Path(unit["data_dir"]).glob("*.*")):
                if f.is_file() and not f.is_symlink():
                    st.write(f"`{f.name}` ({f.stat().st_size / 1024:.1f} KB)")
                    if f.suffix.lower() == ".csv":
                        try:
                            st.dataframe(pd.read_csv(f, nrows=5), width="stretch")
                        except (ValueError, OSError, UnicodeError):
                            st.caption("미리보기 미지원")


def render_notebook_practice(unit, state):
    bundle = load_practice_and_answers(unit)
    questions = bundle.get("questions", [])
    if not questions:
        st.info("등록된 연습문제가 없습니다.")
        return
    scope = f"{state.identity}_{unit['key']}"
    idx = st.selectbox("풀이할 문제를 선택하세요:", list(range(len(questions))), format_func=lambda i: f"Q{i+1}. {questions[i]['title']}", key=f"practice_question_{scope}")
    q = questions[idx]
    practice, answer = st.tabs(["✍️ 연습문제 & 코드 실행기", "💡 모범 답안 & 해설"])
    code_scope = f"code_{scope}_{q['id']}"
    with practice:
        st.markdown(q["description"])
        code = _editor(code_scope, q["starter_code"], "나의 풀이 코드 작성:")
        if st.button("▶ 코드 실행", key=f"run_{code_scope}", type="primary"):
            with st.spinner("격리된 실행 환경에서 계산 중..."):
                res = run_learner_code(code, bundle.get("setup_code", ""), bundle.get("data_dir", ""))
            if res["success"]:
                if res.get("stdout"):
                    st.code(res["stdout"], language="text")
                if res.get("dataframe") is not None:
                    st.dataframe(res["dataframe"], width="stretch")
                for image in res.get("images", []):
                    st.image(image)
                if not res.get("stdout") and res.get("dataframe") is None and not res.get("images"):
                    st.success("코드 실행을 완료했습니다.")
            else:
                st.error("코드 실행 중 오류가 발생했습니다.")
                st.code(res.get("error") or "실행 환경 확인이 필요합니다.", language="text")
    with answer:
        if st.checkbox("모범 답안 코드 확인하기", key=f"answer_{code_scope}"):
            st.code(q["solution_code"], language="python")
            st.markdown(q["interpretation"])
            current = st.session_state["user_codes"].get(code_scope, "")
            if current:
                with st.expander("내 코드와 모범 답안 비교"):
                    st.markdown(generate_diff_html(current, q["solution_code"]), unsafe_allow_html=True)


def close_sql_engines():
    for engine in st.session_state.pop("learning_sql_engines", {}).values():
        try:
            engine.close() if hasattr(engine, "close") else engine.conn.close()
        except Exception:
            pass


def render_sql_practice(unit, state):
    q = unit["sql"]
    st.markdown(q["desc"])
    with st.expander("실습용 테이블 구조"):
        st.markdown("- `customers(customer_id, name, gender, age, city, grade, join_date)`\n- `products(product_id, product_name, category, price, stock)`\n- `orders(order_id, customer_id, product_id, quantity, order_date, status)`")
    backend = st.radio("SQL 실행 엔진", ["DuckDB", "SQLite", "PostgreSQL"], horizontal=True, key=f"sql_backend_{state.identity}")
    pg_dsn = None
    if backend == "PostgreSQL":
        if not state.username:
            st.info("PostgreSQL 실습은 로그인 후 이용할 수 있습니다.")
            return
        pg_dsn = get_database_dsn("practice")
        if not pg_dsn:
            st.info("PostgreSQL 실습 서버가 설정되면 선택할 수 있습니다. 관리자에게 설정을 문의하세요.")
            return
        st.caption("세션별 임시 PostgreSQL 스키마 · 쿼리 단위 자동 commit/rollback")
    engines = st.session_state.setdefault("learning_sql_engines", {})
    if backend not in engines:
        try:
            engines[backend] = PostgresEngine(pg_dsn) if backend == "PostgreSQL" else SQLEngine(backend.lower())
        except Exception:
            st.error("SQL 엔진에 연결할 수 없습니다. 연결 설정을 확인해 주세요.")
            return
    engine = engines[backend]
    if st.button("실습 데이터 초기화", key=f"sql_db_reset_{state.identity}_{backend}"):
        try:
            engine.reset()
            st.success("예제 테이블을 다시 준비했습니다.")
        except Exception:
            st.error("실습 데이터 초기화에 실패했습니다.")
    scope = f"sql_code_{state.identity}_{backend}_{q['id']}"
    code = _editor(scope, q["starter"], "SQL 쿼리 작성:")
    if st.button("▶ SQL 실행", key=f"run_{scope}", type="primary"):
        res = engine.run_query(code)
        if res["success"]:
            st.success(f"조회 성공: {res['row_count']}행")
            if res.get("df") is not None:
                st.dataframe(res["df"], width="stretch")
            if res.get("truncated"):
                st.caption("표시 가능한 행 수를 초과하여 일부 결과만 표시합니다.")
        else:
            st.error(res.get("error") or "SQL 실행 실패")
    with st.expander("💡 모범 SQL 정답 쿼리 및 해설 확인"):
        st.code(q["solution"], language="sql")
        st.markdown(q["explanation"])


def render_global_quiz(categories, state):
    subject = st.sidebar.selectbox("과목 필터", ["all", *SUBJECTS], format_func=lambda s: "전체 과목" if s == "all" else SUBJECTS[s])
    choices = {c["id"]: c["name"] for s, cats in categories.items() if subject in ("all", s) for c in cats if c["id"] != "cheatsheet"}
    cat = st.sidebar.selectbox("카테고리 선택", ["all", *choices], format_func=lambda c: "전체 대단원" if c == "all" else choices[c])
    difficulty = st.sidebar.selectbox("난이도 선택", list(DIFFICULTY_OPTIONS), format_func=DIFFICULTY_OPTIONS.get)
    pool = get_quizzes(category_id=cat, version_id=get_default_version_id(), include_sql=subject in ("all", "sql"), difficulty=difficulty)
    pool = [q for q in pool if q["category_id"] in choices]
    st.subheader("📝 통합 퀴즈")
    render_quiz_section(pool, f"global_{state.identity}_{subject}_{cat}_{difficulty}", state, subject)


def render_profile(categories, state):
    st.subheader("내 학습 기록")
    for subject, cats in categories.items():
        keys = progress_keys(cats, subject)
        done = sum(state.progress.get(k, False) for k in keys)
        st.write(f"{SUBJECTS[subject]} · {done}/{len(keys)} ({done / len(keys):.0%})")
        st.progress(done / len(keys))
        last = state.locations.get(subject, {})
        selected = next((u["title"] for c in cats for u in c["units"] if u["key"] == last.get("unit_key")), "")
        if selected:
            st.caption(f"마지막 학습: {selected} · {ROOMS.get(last.get('room'), '')}")
    if state.store:
        try:
            st.markdown("### 퀴즈 응시 이력")
            st.dataframe(state.store.get_quiz_history(state.username), width="stretch", hide_index=True)
        except AccountError:
            st.error("퀴즈 응시 이력을 불러오지 못했습니다.")
    else:
        st.info("로그인하면 학습 기록이 영구 저장됩니다.")


def render_platform():
    st.title("💻 Code Study 실습 플랫폼")
    store, user = render_account_sidebar()
    with st.sidebar.expander("PostgreSQL · Python 실행 환경 설정 안내"):
        st.markdown("일반 학습자는 **로그인 → SQL 실습실 → PostgreSQL 선택** 순서로 이용합니다. 관리자는 학습기록 DB와 실습 DB를 분리해 설정합니다.")
        st.code('[postgres]\nauth_dsn = "postgresql://USER@HOST/ACCOUNTS_DB"\npractice_dsn = "postgresql://ROLE@HOST/PRACTICE_DB"\nadmin_username = "ADMIN_ID"\nadmin_password = "ADMIN_PASSWORD"\n\n[python_runner]\nurl = "https://runner.example.com"\ntoken = "RUNNER_TOKEN"', language="toml")
        st.markdown("로컬은 `.streamlit/secrets.toml`, Streamlit Cloud는 앱 Settings의 Secrets에 실제 값을 설정합니다. 상세 권한·초기화 방법은 운영문서의 배포 가이드를 참고하세요.")
    if user and user.get("must_change_password"):
        st.warning("비밀번호를 변경한 후 계정 학습 기능을 이용해 주세요.")
        user = None
    state = LearningState(store, user)
    if st.session_state.get("learning_identity") != state.identity:
        close_sql_engines()
        st.session_state["learning_identity"] = state.identity
    categories = subject_categories()
    labels = {**SUBJECTS, "quiz": "📝 통합 퀴즈", "profile": "👤 학습 기록"}
    if user and user.get("is_admin"):
        labels["admin"] = "관리자"
    subject = st.segmented_control("과목 선택", list(labels), default="python", format_func=labels.get, key=f"subject_{state.identity}") or "python"
    st.divider()
    if subject == "quiz":
        render_global_quiz(categories, state)
        return
    if subject == "profile":
        render_profile(categories, state)
        return
    if subject == "admin" and user and user.get("is_admin"):
        totals = {s: len(progress_keys(cats, s)) for s, cats in categories.items()}
        render_admin_panel(store, user, totals)
        return
    if subject not in categories:
        subject = "python"
    category, unit, room = select_lesson(subject, categories[subject], state)
    st.subheader(f"{SUBJECTS[subject]} {ROOMS[room]} · {unit['title']}")
    if unit.get("type") == "html_md":
        if room == "study":
            render_cheatsheet(unit, f"{state.identity}_{unit['key']}")
        else:
            st.info("치트시트는 공부실에서 열람합니다. 실습할 단원을 선택해 주세요.")
        return
    study_or_practice, quiz = st.tabs(["📖 핵심 개념 & 예제" if room == "study" else "✍️ 연습문제 & 답안", "📝 개념 퀴즈"])
    with study_or_practice:
        if subject == "sql":
            if room == "study":
                st.markdown(SQL_STUDY_CONTENT.get(unit["key"], unit["sql"]["desc"]))
                st.code(unit["sql"]["solution"], language="sql")
            else:
                render_sql_practice(unit, state)
        elif room == "study":
            render_notebook_study(unit)
        else:
            render_notebook_practice(unit, state)
    with quiz:
        unit_quiz(category, unit, state, subject)

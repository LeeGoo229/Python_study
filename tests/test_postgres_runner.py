"""PostgreSQL 실습 엔진과 내장 엔진(DuckDB/SQLite) 보안 회귀 테스트.

실제 PostgreSQL 테스트는 TEST_CODESTUDY_PRACTICE_DSN 환경변수가 있을 때만 실행한다.
"""

import os
from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modules.postgres_runner import PostgresEngine, validate_sql
from modules.sql_runner import SQL_CURRICULUM, SQLEngine

DSN = os.environ.get("TEST_CODESTUDY_PRACTICE_DSN")
needs_pg = pytest.mark.skipif(not DSN, reason="TEST_CODESTUDY_PRACTICE_DSN 미설정")


@pytest.fixture()
def pg():
    engine = PostgresEngine(DSN, timeout_ms=1000, max_rows=100)
    yield engine
    engine.close()


# ---------- 내장 엔진 회귀 ----------

@pytest.mark.parametrize("backend", ["duckdb", "sqlite"])
def test_embedded_curriculum_still_runs(backend):
    engine = SQLEngine(backend)
    for item in SQL_CURRICULUM:
        result = engine.run_query(item["solution"])
        assert result["success"], (item["id"], result["error"])
        assert result["row_count"] > 0


@pytest.mark.parametrize("query", [
    "COPY customers TO '/tmp/codestudy_blocked.csv'",
    "SELECT * FROM read_csv('/etc/hosts')",
    "SET enable_external_access=true",
    "ATTACH '/tmp/codestudy_blocked.db' AS x",
])
def test_duckdb_blocks_external_access(query):
    assert not SQLEngine("duckdb").run_query(query)["success"]


@pytest.mark.parametrize("query", [
    "ATTACH DATABASE '/tmp/codestudy_blocked.db' AS x",
    "DETACH DATABASE main",
    "SELECT load_extension('x')",
    "VACUUM INTO '/tmp/codestudy_blocked.db'",
])
def test_sqlite_blocks_attach_and_extensions(query):
    assert not SQLEngine("sqlite").run_query(query)["success"]
    assert not Path("/tmp/codestudy_blocked.db").exists()


# ---------- AST 허용 목록 (DB 불필요) ----------

@pytest.mark.parametrize("sql", [
    "SELECT 1; SELECT 2",
    "COPY customers TO '/tmp/x'",
    "SET search_path = public",
    "BEGIN",
    "CREATE ROLE evil",
    "DO $$ BEGIN NULL; END $$",
    "SELECT * FROM public.users",
    "SELECT * FROM auth.users",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT pg_catalog.pg_sleep(1)",
    "SELECT set_config('statement_timeout','0',false)",
    "SELECT lo_import('/etc/passwd')",
    "SELECT * FROM dblink('x','select 1') AS t(a int)",
    "DROP SCHEMA public",
    "DROP TABLE public.users",
    "DROP DATABASE x",
    "CREATE TABLE public.t (a int)",
    "CREATE TEMP TABLE t AS SELECT * FROM auth.users",
    "EXPLAIN ANALYZE INSERT INTO customers VALUES (9)",
    "EXPLAIN INSERT INTO customers VALUES (9)",
    "EXPLAIN ANALYZE DELETE FROM customers",
    "EXPLAIN ANALYZE WITH d AS (DELETE FROM customers RETURNING *) SELECT * FROM d",
    "EXPLAIN ANALYZE SELECT * INTO copy_t FROM customers",
    "EXPLAIN ANALYZE SELECT * FROM public.users",
    "EXPLAIN ANALYZE SELECT pg_read_file('/etc/passwd')",
    "EXPLAIN (ANALYZE, SETTINGS) SELECT 1",
    "EXPLAIN ANALYZE EXECUTE p",
    "EXPLAIN SELECT 1; SELECT 2",
    "ROLLBACK",
])
def test_validate_rejects(sql):
    with pytest.raises(Exception):
        validate_sql(sql)


@pytest.mark.parametrize("sql", [
    "SELECT * FROM customers WHERE city = 'Seoul'",
    "WITH a AS (SELECT 1 x) SELECT * FROM a",
    "CREATE TEMP TABLE t (a int)",
    "CREATE TABLE t (a int)",
    "INSERT INTO t VALUES (1)",
    "UPDATE t SET a = 2",
    "DELETE FROM t",
    "DROP TABLE IF EXISTS t",
    "DROP TABLE pg_temp.t",
    "SELECT * FROM pg_catalog.pg_tables LIMIT 1",
    "EXPLAIN SELECT * FROM customers",
    "EXPLAIN ANALYZE SELECT * FROM customers WHERE age > 30",
    "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT * FROM customers",
])
def test_validate_accepts(sql):
    validate_sql(sql)


# ---------- 실제 PostgreSQL ----------

@needs_pg
def test_curriculum_matches_duckdb(pg):
    duck = SQLEngine("duckdb")
    for item in SQL_CURRICULUM:
        got = pg.run_query(item["solution"])
        assert got["success"], (item["id"], got["error"])
        assert got["row_count"] == duck.run_query(item["solution"])["row_count"], item["id"]


@needs_pg
def test_temp_ddl_dml_persists_then_reset_clears(pg):
    assert pg.run_query("CREATE TABLE memo (a int)")["success"]  # 비한정 CREATE도 임시 테이블
    assert pg.run_query("INSERT INTO memo VALUES (1), (2)")["df"]["Count"][0] == 2
    assert pg.run_query("SELECT * FROM memo")["row_count"] == 2
    assert pg.run_query("DELETE FROM customers")["success"]
    pg.reset()
    assert not pg.run_query("SELECT * FROM memo")["success"]
    assert pg.run_query("SELECT * FROM customers")["row_count"] == 8


@needs_pg
def test_error_rolls_back_and_session_recovers(pg):
    assert not pg.run_query("SELECT * FROM no_such_table")["success"]
    assert not pg.run_query("INSERT INTO customers VALUES (1, 'dup', 'M', 1, 'x', 'y', '2023-01-01')")["success"]
    assert pg.run_query("SELECT * FROM customers")["row_count"] == 8


@needs_pg
def test_connections_are_isolated():
    a, b = PostgresEngine(DSN), PostgresEngine(DSN)
    try:
        a.run_query("DELETE FROM customers")
        assert b.run_query("SELECT * FROM customers")["row_count"] == 8
    finally:
        a.close()
        b.close()


@needs_pg
def test_timeout_and_row_limit(pg):
    slow = pg.run_query("SELECT count(*) FROM generate_series(1, 300000000) a")
    assert not slow["success"] and "timeout" in slow["error"].lower()
    assert pg.run_query("SELECT 1")["success"]  # 타임아웃 후에도 세션 복구
    big = pg.run_query("SELECT * FROM generate_series(1, 5000)")
    assert big["row_count"] == 100 and big["truncated"]


@needs_pg
def test_blocked_input_and_no_dsn_leak(pg):
    for sql in ("SELECT pg_read_file('/etc/passwd')", "SELECT 1; SELECT 2", "SELECT * FROM public.x"):
        r = pg.run_query(sql)
        assert not r["success"] and DSN not in r["error"]
    with pytest.raises(RuntimeError) as exc:
        PostgresEngine(DSN.replace("dbname=", "dbname=no_such_db_"))
    assert "socket" not in str(exc.value) and "user=" not in str(exc.value)


@needs_pg
def test_explain_select_runs_and_analyze_dml_blocked(pg):
    assert pg.run_query("EXPLAIN SELECT * FROM customers WHERE age > 30")["success"]
    plan = pg.run_query("EXPLAIN ANALYZE SELECT * FROM customers")
    assert plan["success"] and "Execution Time" in "\n".join(plan["df"].iloc[:, 0])
    assert not pg.run_query("EXPLAIN ANALYZE DELETE FROM customers")["success"]
    assert not pg.run_query(
        "EXPLAIN ANALYZE WITH d AS (DELETE FROM customers RETURNING *) SELECT * FROM d")["success"]
    assert pg.run_query("SELECT * FROM customers")["row_count"] == 8


@needs_pg
@pytest.mark.parametrize("sql", ["BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT a"])
def test_transaction_control_is_notice_only(pg, sql):
    r = pg.run_query(sql)
    assert not r["success"] and "자동 commit" in r["error"]

"""SQL 공부실 교재(SQL_STUDY_CONTENT)와 PostgreSQL 치트시트 검증.

PostgreSQL 실행 검증은 환경변수 CODESTUDY_PG_DSN(격리된 테스트 DB)이 있을 때만 수행합니다.
"""

import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from modules.sql_runner import SQLEngine
from modules.sql_study import SQL_CHEATSHEET_PATH, SQL_STUDY_CONTENT

FENCE = re.compile(r"```sql\n(.*?)\n```\s*\n(?:결과:\s*\n)?\s*((?:\|[^\n]*\n?)+)", re.S)


def _cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _blocks(md):
    """(sql, 헤더, 행들) 목록. SQL 뒤의 첫 마크다운 표가 기대 결과입니다."""
    out = []
    for sql, tbl in FENCE.findall(md):
        lines = [l for l in tbl.strip().split("\n") if l.startswith("|")]
        out.append((sql, _cells(lines[0]), [tuple(_cells(l)) for l in lines[2:]]))
    return out


def _norm(v):
    if v is None or str(v) in ("<NA>", "NaN", "nan", "None"):
        return "NULL"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)) or type(v).__name__ == "Decimal":
        return f"{float(v):.4f}".rstrip("0").rstrip(".")
    return str(v).strip()


def _expected(rows):
    out = []
    for r in rows:
        out.append(tuple(f"{float(v):.4f}".rstrip("0").rstrip(".") if re.fullmatch(r"-?\d+(\.\d+)?", v) else v for v in r))
    return out


def test_study_units_cover_sql_1_to_10():
    assert list(SQL_STUDY_CONTENT) == [f"sql_{i}" for i in range(1, 11)]
    for key, md in SQL_STUDY_CONTENT.items():
        assert isinstance(md, str) and md.startswith("###"), key
        assert "```sql" in md and "| --- |" in md, key


@pytest.mark.parametrize("key", list(SQL_STUDY_CONTENT))
def test_unit_examples_match_builtin_engine(key):
    engine = SQLEngine()
    blocks = _blocks(SQL_STUDY_CONTENT[key])
    assert blocks, key
    for sql, header, rows in blocks:
        res = engine.run_query(sql)
        assert res["success"], res["error"]
        df = res["df"]
        assert list(df.columns) == header
        got = [tuple(_norm(v) for v in r) for r in df.itertuples(index=False)]
        assert got == _expected(rows)


@pytest.fixture(scope="module")
def sheet():
    assert SQL_CHEATSHEET_PATH.name == "PostgreSQL_Cheat_Sheet.md"
    assert SQL_CHEATSHEET_PATH.exists()
    return SQL_CHEATSHEET_PATH.read_text(encoding="utf-8")


def test_cheatsheet_covers_required_topics(sheet):
    for word in ["SELECT", "GROUP BY", "HAVING", "JOIN", "CREATE TEMP TABLE", "INSERT", "UPDATE", "DELETE",
                 "WITH RECURSIVE", "OVER (", "date_trunc", "split_part", "CREATE INDEX", "EXPLAIN",
                 "SAVEPOINT", "IDENTITY", "REFERENCES", "CREATE TEMP VIEW", "NTILE", "UNION ALL", "ILIKE", "RETURNING", "ON CONFLICT", "jsonb", "ARRAY", "pg_temp", "호환:"]:
        assert word in sheet, word
    assert len(_blocks(sheet)) >= 20


def test_cheatsheet_formats_are_consistent(sheet):
    html_path = SQL_CHEATSHEET_PATH.with_suffix(".html")
    pdf_path = SQL_CHEATSHEET_PATH.with_suffix(".pdf")
    page = html_path.read_text(encoding="utf-8")
    for h in re.findall(r"^#{1,3} (.+)$", sheet, re.M):
        assert re.sub(r"[`*]", "", h) in re.sub(r"</?code>|</?strong>", "", page), h
    assert page.count("<pre>") == len(_blocks(sheet))
    pdf = pdf_path.read_bytes()
    assert pdf.startswith(b"%PDF") and b"%%EOF" in pdf[-1024:] and len(pdf) > 50_000


_SCAN = re.compile(r"Seq Scan|Index Only Scan|Index Scan|Bitmap Heap Scan")


def _plan_matches(actual, expected):
    """EXPLAIN 출력은 버전별 문구가 달라질 수 있어 접근 방식 종류와 조건식만 비교합니다."""
    act, exp = "\n".join(r[0] for r in actual), "\n".join(r[0] for r in expected)
    exp_scan, act_scan = _SCAN.search(exp), _SCAN.search(act)
    if not (exp_scan and act_scan):
        return False
    if exp_scan.group().startswith("Seq") != act_scan.group().startswith("Seq"):
        return False
    squash = lambda t: re.sub(r"\s+", "", t)
    return all(squash(c) in squash(act) for c in re.findall(r"\(.*\)", exp))


def _split(sql):
    pglast = pytest.importorskip("pglast")
    return [s for s in pglast.split(sql) if s.strip()]


def _run(conn, sql):
    last = None
    for st in _split(sql):
        cur = conn.execute(st)
        if cur.description:
            last = ([d[0] if isinstance(d, tuple) else d.name for d in cur.description], cur.fetchall())
    return last


def test_cheatsheet_examples_on_duckdb(sheet):
    duckdb = pytest.importorskip("duckdb")
    checked = 0
    for line_sql, header, rows in _blocks(sheet):
        idx = sheet.index(line_sql)
        compat = re.findall(r"호환: .*", sheet[:idx])[-1]
        if "DuckDB ✅" not in compat:
            continue
        res = _run(duckdb.connect(":memory:"), line_sql)
        assert res[0] == header
        assert [tuple(_norm(v) for v in r) for r in res[1]] == _expected(rows), line_sql
        checked += 1
    assert checked >= 15


def test_plan_matcher_tolerates_wording_but_not_scan_type():
    exp = [("Index Scan using big_id_idx on big",), ("Index Cond: (id = 500)",)]
    assert _plan_matches([("Index Scan using other_name on big",), ("  Index Cond: (id = 500)",)], exp)
    assert not _plan_matches([("Seq Scan on big",), ("  Filter: (id = 500)",)], exp)
    assert not _plan_matches([("Index Scan on big",), ("  Index Cond: (id = 5)",)], exp)


def test_cheatsheet_examples_on_postgres(sheet):
    dsn = os.environ.get("CODESTUDY_PG_DSN")
    if not dsn:
        pytest.skip("CODESTUDY_PG_DSN 미설정")
    psycopg = pytest.importorskip("psycopg")
    for sql, header, rows in _blocks(sheet):
        with psycopg.connect(dsn, autocommit=True) as conn:
            res = _run(conn, sql)
        assert res[0] == header
        got = [tuple(_norm(v) for v in r) for r in res[1]]
        if header == ["QUERY PLAN"]:
            assert _plan_matches(got, rows), (sql, got)
        else:
            assert got == _expected(rows), sql

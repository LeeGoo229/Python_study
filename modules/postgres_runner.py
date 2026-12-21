"""
postgres_runner.py
PostgreSQL 실습 엔진: SQLEngine과 같은 run_query 계약(success/df/error/row_count)을 따른다.
연결마다 pg_temp 스키마에 customers/products/orders를 시드하고, 입력은 pglast AST 허용 목록으로
단일 문장만 통과시킨다. 실제 격리 경계는 전용 DB 역할(운영문서/postgres_practice_role.sql)이다.

EXPLAIN [ANALYZE] 는 내부 문장이 SELECT일 때만 허용한다(데이터 변경 CTE 포함 DML은 ANALYZE 여부와 무관하게 차단).
트랜잭션 제어문(BEGIN/COMMIT/ROLLBACK/SAVEPOINT)은 실행할 수 없다: run_query 한 번이 한 트랜잭션이며
성공하면 자동 commit, 오류면 자동 rollback 된다. UI는 이 문장들을 "안내 전용(실행 불가)"으로 표시하면 되고,
실행을 시도하면 TRANSACTION_NOTICE 메시지가 error 로 돌아온다.
"""

import pandas as pd
import psycopg
from pglast import parse_sql
from pglast.visitors import Visitor

from modules.sql_runner import SEED_SQL

_ALLOWED_STMTS = {
    "SelectStmt", "InsertStmt", "UpdateStmt", "DeleteStmt", "CreateStmt", "CreateTableAsStmt",
    "ViewStmt", "IndexStmt", "AlterTableStmt", "DropStmt", "TruncateStmt", "ExplainStmt",
}
_EXPLAIN_OPTIONS = {"analyze", "verbose", "costs", "buffers", "timing", "summary", "format"}
_DML = ("InsertStmt", "UpdateStmt", "DeleteStmt", "MergeStmt")
TRANSACTION_NOTICE = ("트랜잭션 제어문(BEGIN/COMMIT/ROLLBACK 등)은 실행할 수 없습니다. "
                      "쿼리 한 번이 한 트랜잭션이며 성공하면 자동 commit, 오류가 나면 자동 rollback 됩니다.")
_DROP_TYPES = {"OBJECT_TABLE", "OBJECT_VIEW", "OBJECT_INDEX"}
_ALLOWED_SCHEMAS = {None, "", "pg_temp", "pg_catalog"}
# 파일·네트워크·설정·대용량 객체 함수 (역할 권한과 별개로 입력 단계에서 한 번 더 차단)
_BLOCKED_FUNC_PREFIXES = ("pg_", "lo_", "dblink", "set_config", "current_setting",
                          "query_to_xml", "table_to_xml", "schema_to_xml", "database_to_xml",
                          "cursor_to_xml")


class _Guard(Visitor):
    def __init__(self, read_only=False):
        super().__init__()
        self.read_only = read_only

    def visit(self, ancestors, node):
        if self.read_only and type(node).__name__ in _DML:
            raise ValueError("EXPLAIN은 데이터를 변경하는 문장을 포함할 수 없습니다.")

    def visit_RangeVar(self, ancestors, node):
        if node.catalogname or node.schemaname not in _ALLOWED_SCHEMAS:
            raise ValueError("pg_temp 스키마 밖의 객체에는 접근할 수 없습니다.")

    def visit_FuncCall(self, ancestors, node):
        names = [n.sval.lower() for n in node.funcname]
        if len(names) > 1 and names[0] != "pg_catalog":
            raise ValueError("스키마가 지정된 함수는 사용할 수 없습니다.")
        if names[-1].startswith(_BLOCKED_FUNC_PREFIXES):
            raise ValueError(f"허용되지 않은 함수입니다: {names[-1]}")

    def visit_DropStmt(self, ancestors, node):
        if node.removeType.name not in _DROP_TYPES:
            raise ValueError("테이블·뷰·인덱스만 삭제할 수 있습니다.")
        if any(len(o) > 2 or (len(o) == 2 and o[0].sval != "pg_temp") for o in node.objects):
            raise ValueError("pg_temp 스키마 밖의 객체는 삭제할 수 없습니다.")


def validate_sql(sql: str) -> None:
    """허용되지 않은 SQL이면 ValueError, 문법 오류면 pglast ParseError를 던진다."""
    stmts = parse_sql(sql)
    if len(stmts) != 1:
        raise ValueError("한 번에 하나의 SQL문만 실행할 수 있습니다.")
    stmt = stmts[0].stmt
    kind = type(stmt).__name__
    if kind == "TransactionStmt":
        raise ValueError(TRANSACTION_NOTICE)
    if kind not in _ALLOWED_STMTS:
        raise ValueError(f"허용되지 않은 SQL문입니다: {kind}")
    if kind == "ExplainStmt":
        if type(stmt.query).__name__ != "SelectStmt" or stmt.query.intoClause:
            raise ValueError("EXPLAIN은 SELECT문에만 사용할 수 있습니다.")
        if any(o.defname.lower() not in _EXPLAIN_OPTIONS for o in stmt.options or ()):
            raise ValueError("허용되지 않은 EXPLAIN 옵션입니다.")
    _Guard(read_only=kind == "ExplainStmt")(stmts)


class PostgresEngine:
    def __init__(self, dsn: str, *, timeout_ms: int = 5000, max_rows: int = 1000):
        self._dsn = dsn
        self._timeout_ms = timeout_ms
        self.max_rows = max_rows
        self.conn = None
        self._connect()

    def _connect(self):
        try:
            self.conn = psycopg.connect(
                self._dsn,
                connect_timeout=5,
                # search_path를 pg_temp 우선으로 고정: 비한정 CREATE TABLE도 임시 테이블이 된다.
                options=(f"-c statement_timeout={self._timeout_ms} -c lock_timeout={self._timeout_ms}"
                         f" -c idle_in_transaction_session_timeout=60000"
                         f" -c search_path=pg_temp,pg_catalog"),
            )
            self.conn.execute(SEED_SQL.replace("CREATE TABLE", "CREATE TEMP TABLE"))
            self.conn.commit()
        except psycopg.Error:
            self.close()
            raise RuntimeError("PostgreSQL 연결에 실패했습니다.") from None  # DSN·서버 정보 노출 방지

    def _clean(self, text: str) -> str:
        return text.replace(self._dsn, "***")

    def reset(self):
        """연결을 닫고 새로 열어 임시 객체를 모두 버리고 시드를 다시 만든다."""
        self.close()
        self._connect()

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except psycopg.Error:
                pass
            self.conn = None

    def run_query(self, query: str) -> dict:
        clean_query = query.strip()
        if not clean_query:
            return {"success": False, "df": None, "error": "쿼리가 비어 있습니다.", "row_count": 0}
        try:
            validate_sql(clean_query)
            if self.conn is None or self.conn.closed or self.conn.broken:
                self.reset()
            with self.conn.cursor() as cur:
                cur.execute(clean_query)
                if cur.description:
                    rows = cur.fetchmany(self.max_rows + 1)
                    truncated = len(rows) > self.max_rows
                    df = pd.DataFrame(rows[: self.max_rows], columns=[d.name for d in cur.description])
                else:
                    truncated = False
                    df = pd.DataFrame({"Count": [cur.rowcount]}) if cur.rowcount >= 0 else pd.DataFrame()
            self.conn.commit()
            return {"success": True, "df": df, "error": None, "row_count": len(df), "truncated": truncated}
        except Exception as e:
            try:
                if self.conn is not None and not self.conn.closed:
                    self.conn.rollback()
            except psycopg.Error:
                pass
            return {"success": False, "df": None, "error": self._clean(str(e)), "row_count": 0}

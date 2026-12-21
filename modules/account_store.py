"""Account-only PostgreSQL storage. Provision codestudy_accounts for the auth role."""

from contextlib import contextmanager
from time import monotonic, sleep
import unicodedata

import psycopg
from psycopg.rows import dict_row
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError


class AccountError(RuntimeError):
    """Safe, user-facing account failure."""


_SUBJECTS = ("python", "sql", "statistics")
_ROOMS = ("study", "practice")
_PUBLIC = "username, is_admin, active, must_change_password, credential_version"
_HASHER = PasswordHasher(type=Type.ID)
_FAILURES: dict[str, list[float]] = {}
_MAX_FAILURES, _LOCK_SECONDS = 5, 300


def normalize_username(username: str) -> str:
    name = unicodedata.normalize("NFKC", username).strip().casefold()
    if not 1 <= len(name) <= 64 or not all(c.isalnum() or c in "._-" for c in name):
        raise AccountError("아이디는 1~64자의 문자, 숫자, 점, 밑줄, 하이픈만 사용할 수 있습니다.")
    return name


def _hash_password(password: str) -> str:
    if not 8 <= len(password) <= 256:
        raise AccountError("비밀번호는 8~256자로 입력해 주세요.")
    return _HASHER.hash(password)


def _verify_password(encoded: str, password: str) -> bool:
    if not 1 <= len(password) <= 256:
        return False
    try:
        return _HASHER.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def _validate_location(subject: str, unit_key: str, room: str) -> None:
    if subject not in _SUBJECTS or room not in _ROOMS or not unit_key or "\x00" in unit_key:
        raise AccountError("학습 위치가 올바르지 않습니다.")


class AccountStore:
    def __init__(self, dsn: str):
        self._dsn = dsn

    @contextmanager
    def _connection(self):
        try:
            with psycopg.connect(self._dsn, row_factory=dict_row, connect_timeout=5) as conn:
                yield conn
        except psycopg.Error:
            raise AccountError("계정 데이터베이스에 연결하거나 저장할 수 없습니다.") from None

    def initialize(self, admin_username=None, admin_password=None) -> bool:
        """Create tables and bootstrap a missing admin; return active admin availability.

        Prefer a schema pre-created by the database owner, owned by the restricted
        auth role. No database-wide CREATE is needed in that deployment.
        """
        with self._connection() as conn:
            # Serialize first-use DDL and bootstrap across processes and sessions.
            conn.execute("SELECT pg_advisory_xact_lock(54653301)")
            if not conn.execute("SELECT to_regnamespace('codestudy_accounts') AS schema").fetchone()["schema"]:
                conn.execute("CREATE SCHEMA codestudy_accounts")
            conn.execute("""CREATE TABLE IF NOT EXISTS codestudy_accounts.accounts (
                username text PRIMARY KEY,
                password_hash text NOT NULL,
                is_admin boolean NOT NULL DEFAULT false,
                active boolean NOT NULL DEFAULT true,
                must_change_password boolean NOT NULL DEFAULT false,
                credential_version bigint NOT NULL DEFAULT 0
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS codestudy_accounts.progress (
                username text NOT NULL REFERENCES codestudy_accounts.accounts(username),
                subject text NOT NULL CHECK (subject IN ('python', 'sql', 'statistics')),
                unit_key text NOT NULL CHECK (unit_key <> ''),
                room text NOT NULL CHECK (room IN ('study', 'practice')),
                completed boolean NOT NULL,
                PRIMARY KEY (username, subject, unit_key, room)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS codestudy_accounts.last_locations (
                username text NOT NULL REFERENCES codestudy_accounts.accounts(username),
                subject text NOT NULL CHECK (subject IN ('python', 'sql', 'statistics')),
                unit_key text NOT NULL CHECK (unit_key <> ''),
                room text NOT NULL CHECK (room IN ('study', 'practice')),
                PRIMARY KEY (username, subject)
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS codestudy_accounts.quiz_attempts (
                username text NOT NULL REFERENCES codestudy_accounts.accounts(username),
                attempt_id text NOT NULL CHECK (attempt_id <> ''),
                subject text NOT NULL CHECK (subject IN ('python', 'sql', 'statistics', 'all')),
                unit_key text NOT NULL CHECK (unit_key <> ''),
                correct integer NOT NULL CHECK (correct >= 0),
                total integer NOT NULL CHECK (total > 0 AND correct <= total),
                timestamp timestamptz NOT NULL DEFAULT now(),
                PRIMARY KEY (username, attempt_id)
            )""")
            # Upgrade tables created before the integrated quiz ('all') existed.
            conn.execute("ALTER TABLE codestudy_accounts.quiz_attempts DROP CONSTRAINT IF EXISTS quiz_attempts_subject_check")
            conn.execute("""ALTER TABLE codestudy_accounts.quiz_attempts ADD CONSTRAINT quiz_attempts_subject_check
                CHECK (subject IN ('python', 'sql', 'statistics', 'all'))""")
            if admin_username and admin_password:
                try:
                    name = normalize_username(admin_username)
                    exists = conn.execute("SELECT 1 FROM codestudy_accounts.accounts WHERE username = %s",
                                          (name,)).fetchone()
                    if not exists:
                        conn.execute("""INSERT INTO codestudy_accounts.accounts
                            (username, password_hash, is_admin) VALUES (%s, %s, true)
                            ON CONFLICT (username) DO NOTHING""", (name, _hash_password(admin_password)))
                except AccountError:
                    # Invalid bootstrap settings must not prevent guest or self signup.
                    pass
            return conn.execute("""SELECT EXISTS (SELECT 1 FROM codestudy_accounts.accounts
                WHERE is_admin AND active) AS available""").fetchone()["available"]

    def register(self, username: str, password: str) -> dict:
        name = normalize_username(username)
        encoded = _hash_password(password)
        with self._connection() as conn:
            result = conn.execute(f"""INSERT INTO codestudy_accounts.accounts (username, password_hash)
                VALUES (%s, %s) ON CONFLICT (username) DO NOTHING RETURNING {_PUBLIC}""",
                                  (name, encoded)).fetchone()
            if result is None:
                raise AccountError("이미 사용 중인 아이디입니다.")
            return result

    def authenticate(self, username: str, password: str) -> dict | None:
        started = monotonic()
        try:
            name = normalize_username(username)
        except AccountError:
            name = None
        if name is not None:
            # shortcut: per-process limiter, not shared across workers; use DB counters if scaled out.
            fails = [t for t in _FAILURES.get(name, []) if started - t < _LOCK_SECONDS]
            _FAILURES[name] = fails
            if len(fails) >= _MAX_FAILURES:
                raise AccountError("로그인 시도가 너무 많습니다. 잠시 후 다시 시도해 주세요.")
            with self._connection() as conn:
                row = conn.execute(f"""SELECT {_PUBLIC}, password_hash FROM codestudy_accounts.accounts
                    WHERE username = %s FOR SHARE""", (name,)).fetchone()
                if row and row["active"] and _verify_password(row["password_hash"], password):
                    row.pop("password_hash")
                    _FAILURES.pop(name, None)
                    return row
            fails.append(started)
            if len(_FAILURES) > 10000:  # bound memory under username spraying
                _FAILURES.clear()
        # Apply the same minimum delay to unknown, inactive and incorrect accounts.
        sleep(max(0, 0.75 - (monotonic() - started)))
        return None

    def get_user(self, username: str) -> dict | None:
        with self._connection() as conn:
            return conn.execute(f"SELECT {_PUBLIC} FROM codestudy_accounts.accounts WHERE username = %s",
                                (normalize_username(username),)).fetchone()

    def change_password(self, username: str, current_password: str, new_password: str) -> dict:
        name = normalize_username(username)
        encoded = _hash_password(new_password)
        with self._connection() as conn:
            row = conn.execute("""SELECT password_hash, active FROM codestudy_accounts.accounts
                WHERE username = %s FOR UPDATE""", (name,)).fetchone()
            if not row or not row["active"] or not _verify_password(row["password_hash"], current_password):
                raise AccountError("현재 비밀번호를 확인해 주세요.")
            return conn.execute(f"""UPDATE codestudy_accounts.accounts SET password_hash = %s,
                must_change_password = false, credential_version = credential_version + 1
                WHERE username = %s RETURNING {_PUBLIC}""", (encoded, name)).fetchone()

    def _require_user(self, conn, username: str, *, admin=False) -> str:
        name = normalize_username(username)
        row = conn.execute("""SELECT active, is_admin, must_change_password FROM codestudy_accounts.accounts
            WHERE username = %s FOR SHARE""", (name,)).fetchone()
        if not row or not row["active"] or row["must_change_password"] or (admin and not row["is_admin"]):
            raise AccountError("이 작업을 수행할 권한이 없습니다.")
        return name

    def admin_list_users(self, admin_username: str) -> list[dict]:
        with self._connection() as conn:
            self._require_user(conn, admin_username, admin=True)
            return conn.execute(f"""SELECT {_PUBLIC} FROM codestudy_accounts.accounts
                WHERE NOT is_admin ORDER BY username""").fetchall()

    def admin_reset_password(self, admin_username: str, username: str, new_password: str) -> None:
        with self._connection() as conn:
            self._require_user(conn, admin_username, admin=True)
            result = conn.execute("""UPDATE codestudy_accounts.accounts SET password_hash = %s,
                must_change_password = true, credential_version = credential_version + 1
                WHERE username = %s AND NOT is_admin""",
                                  (_hash_password(new_password), normalize_username(username)))
            if not result.rowcount:
                raise AccountError("학습자 계정을 찾을 수 없습니다.")

    def admin_set_active(self, admin_username: str, username: str, active: bool) -> None:
        with self._connection() as conn:
            self._require_user(conn, admin_username, admin=True)
            result = conn.execute("""UPDATE codestudy_accounts.accounts SET active = %s,
                credential_version = credential_version + 1 WHERE username = %s AND NOT is_admin""",
                                  (active, normalize_username(username)))
            if not result.rowcount:
                raise AccountError("학습자 계정을 찾을 수 없습니다.")

    @staticmethod
    def _progress(conn, name: str) -> dict[tuple[str, str, str], bool]:
        rows = conn.execute("""SELECT subject, unit_key, room, completed FROM codestudy_accounts.progress
            WHERE username = %s""", (name,)).fetchall()
        return {(row["subject"], row["unit_key"], row["room"]): row["completed"] for row in rows}

    def get_progress(self, username: str) -> dict[tuple[str, str, str], bool]:
        with self._connection() as conn:
            return self._progress(conn, self._require_user(conn, username))

    def set_progress(self, username: str, subject: str, unit_key: str, room: str, completed: bool) -> None:
        _validate_location(subject, unit_key, room)
        with self._connection() as conn:
            name = self._require_user(conn, username)
            conn.execute("""INSERT INTO codestudy_accounts.progress (username, subject, unit_key, room, completed)
                VALUES (%s, %s, %s, %s, %s) ON CONFLICT (username, subject, unit_key, room)
                DO UPDATE SET completed = EXCLUDED.completed""", (name, subject, unit_key, room, completed))

    def get_last_locations(self, username: str) -> dict[str, dict]:
        with self._connection() as conn:
            name = self._require_user(conn, username)
            rows = conn.execute("""SELECT subject, unit_key, room FROM codestudy_accounts.last_locations
                WHERE username = %s""", (name,)).fetchall()
            return {row["subject"]: {"unit_key": row["unit_key"], "room": row["room"]} for row in rows}

    def set_last_location(self, username: str, subject: str, unit_key: str, room: str) -> None:
        _validate_location(subject, unit_key, room)
        with self._connection() as conn:
            name = self._require_user(conn, username)
            conn.execute("""INSERT INTO codestudy_accounts.last_locations (username, subject, unit_key, room)
                VALUES (%s, %s, %s, %s) ON CONFLICT (username, subject)
                DO UPDATE SET unit_key = EXCLUDED.unit_key, room = EXCLUDED.room""",
                         (name, subject, unit_key, room))

    def save_quiz_attempt(self, username: str, attempt_id: str, subject: str, unit_key: str,
                          correct: int, total: int) -> None:
        if subject != "all":
            _validate_location(subject, unit_key, "study")
        if not unit_key or "\x00" in unit_key or not attempt_id or "\x00" in attempt_id or not 0 <= correct <= total or total <= 0:
            raise AccountError("퀴즈 기록이 올바르지 않습니다.")
        with self._connection() as conn:
            name = self._require_user(conn, username)
            conn.execute("""INSERT INTO codestudy_accounts.quiz_attempts
                (username, attempt_id, subject, unit_key, correct, total) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (username, attempt_id) DO UPDATE SET subject = EXCLUDED.subject,
                unit_key = EXCLUDED.unit_key, correct = EXCLUDED.correct, total = EXCLUDED.total""",
                         (name, attempt_id, subject, unit_key, correct, total))

    @staticmethod
    def _quiz_history(conn, name: str) -> list[dict]:
        return conn.execute("""SELECT attempt_id, subject, unit_key, correct, total, timestamp
            FROM codestudy_accounts.quiz_attempts WHERE username = %s ORDER BY timestamp DESC, attempt_id""",
                            (name,)).fetchall()

    def get_quiz_history(self, username: str) -> list[dict]:
        with self._connection() as conn:
            return self._quiz_history(conn, self._require_user(conn, username))

    def admin_get_details(self, admin_username: str, username: str) -> dict:
        with self._connection() as conn:
            self._require_user(conn, admin_username, admin=True)
            name = normalize_username(username)
            user = conn.execute(f"""SELECT {_PUBLIC} FROM codestudy_accounts.accounts
                WHERE username = %s AND NOT is_admin""", (name,)).fetchone()
            if not user:
                raise AccountError("학습자 계정을 찾을 수 없습니다.")
            return {"user": user, "progress": self._progress(conn, name),
                    "quiz_history": self._quiz_history(conn, name)}

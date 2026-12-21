"""학습자 파이썬 코드를 원격 격리 실행 서비스(runner_service)로 보내는 앱 쪽 커넥터.

이 모듈은 사용자 코드를 앱 프로세스에서 절대 exec 하지 않습니다.
설정: CODESTUDY_RUNNER_URL / CODESTUDY_RUNNER_TOKEN (환경변수 우선, 없으면 st.secrets["python_runner"]["url"/"token"]).
"""

import base64
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 20, 3 * 1024 * 1024, 5 * 1024 * 1024
MAX_RESPONSE = 16 * 1024 * 1024
HTTP_TIMEOUT = 40  # 러너 실행 제한(기본 20초)보다 길게
LOOPBACK = {"127.0.0.1", "::1", "localhost"}

NOT_CONFIGURED = (
    "코드 실행 서비스가 설정되지 않아 실행할 수 없습니다. 관리자는 환경변수 "
    "CODESTUDY_RUNNER_URL / CODESTUDY_RUNNER_TOKEN 또는 .streamlit/secrets.toml 의 "
    "[python_runner] url / token 을 설정해 주세요. (앱 안에서는 코드를 실행하지 않습니다.)"
)


class RunnerError(Exception):
    """사용자에게 그대로 보여도 안전한(토큰 미포함) 한국어 메시지를 담는다."""


def _secret(key: str) -> Optional[str]:
    try:
        import streamlit as st

        return st.secrets["python_runner"][key]
    except Exception:  # secrets.toml 없음(FileNotFoundError)·키 없음(KeyError)·streamlit 미설치
        return None


def get_config() -> Tuple[str, str]:
    """(url, token) 반환. 누락이거나 안전하지 않은 URL이면 RunnerError."""
    url = (os.environ.get("CODESTUDY_RUNNER_URL") or _secret("url") or "").strip()
    token = (os.environ.get("CODESTUDY_RUNNER_TOKEN") or _secret("token") or "").strip()
    if not url or not token:
        raise RunnerError(NOT_CONFIGURED)
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise RunnerError("코드 실행 서비스 URL 형식이 올바르지 않습니다. (http(s)://호스트:포트)")
    if u.scheme == "http" and u.hostname not in LOOPBACK:
        raise RunnerError("코드 실행 서비스 URL 은 HTTPS 여야 합니다. (로컬 테스트용 loopback 만 HTTP 허용)")
    return url.rstrip("/"), token


def _safe_name(name: str) -> bool:
    # runner_service/server.py 의 safe_name 과 같은 규칙(서버가 최종 검증)
    return 0 < len(name) <= 100 and not name.startswith(".") and name.isprintable() and not any(
        c in name for c in "/\\\0"
    )


def collect_files(data_dir: str) -> Dict[str, str]:
    """카탈로그가 준 data_dir 직속의 일반 파일만 base64로 모읍니다. 심볼릭 링크·하위 폴더·호스트 경로는 보내지 않습니다."""
    if not data_dir:
        return {}
    root = Path(data_dir)
    if root.is_symlink():
        raise RunnerError("데이터 폴더가 심볼릭 링크라 전송할 수 없습니다.")
    if not root.is_dir():
        return {}
    files, total = {}, 0
    for entry in sorted(os.scandir(root), key=lambda e: e.name):
        if entry.is_symlink() or not entry.is_file(follow_symlinks=False) or not _safe_name(entry.name):
            continue
        size = entry.stat(follow_symlinks=False).st_size
        total += size
        if len(files) >= MAX_FILES or size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            raise RunnerError("실습 데이터 파일이 크기/개수 제한을 초과했습니다.")
        files[entry.name] = base64.b64encode(Path(entry.path).read_bytes()).decode("ascii")
    return files


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # 토큰이 다른 호스트로 새지 않게 리다이렉트 금지
        return None


def _post(url: str, token: str, body: dict) -> dict:
    req = urllib.request.Request(
        url + "/run",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=HTTP_TIMEOUT) as resp:
            raw = resp.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as e:
        msgs = {401: "코드 실행 서비스 인증에 실패했습니다. 토큰 설정을 확인하세요.",
                429: "실행 요청이 많습니다. 잠시 후 다시 시도하세요.",
                413: "코드 또는 데이터가 너무 큽니다.", 400: "요청이 거부되었습니다(코드/데이터 형식 또는 크기)."}
        raise RunnerError(msgs.get(e.code, f"코드 실행 서비스 오류 (HTTP {e.code})"))
    except (urllib.error.URLError, OSError):  # 타임아웃 포함. 예외 문자열에 URL이 섞이지 않게 고정 문구 사용
        raise RunnerError("코드 실행 서비스에 연결할 수 없습니다. 잠시 후 다시 시도하세요.")
    if len(raw) > MAX_RESPONSE:
        raise RunnerError("코드 실행 서비스 응답이 너무 큽니다.")
    try:
        data = json.loads(raw)
    except ValueError:
        raise RunnerError("코드 실행 서비스 응답을 해석할 수 없습니다.")
    if not isinstance(data, dict):
        raise RunnerError("코드 실행 서비스 응답 형식이 올바르지 않습니다.")
    return data


def _to_result(data: dict) -> Dict[str, Any]:
    """서비스 응답 검증 후 기존 run_python_code 와 같은 키의 결과로 변환(figures 는 항상 [], 이미지는 'images' bytes 목록)."""
    if not isinstance(data.get("success"), bool) or not isinstance(data.get("stdout"), str) \
            or not isinstance(data.get("stderr"), str):
        raise RunnerError("코드 실행 서비스 응답 형식이 올바르지 않습니다.")
    images = []
    for b64 in data.get("images") or []:
        try:
            images.append(base64.b64decode(b64, validate=True))
        except (ValueError, TypeError):
            raise RunnerError("코드 실행 서비스 응답의 이미지가 올바르지 않습니다.")
    df = None
    frame = data.get("dataframe")
    if frame is not None:
        if not isinstance(frame, dict) or not isinstance(frame.get("columns"), list) \
                or not isinstance(frame.get("rows"), list):
            raise RunnerError("코드 실행 서비스 응답의 표 형식이 올바르지 않습니다.")
        import pandas as pd

        df = pd.DataFrame(frame["rows"], columns=frame["columns"])
    error = data.get("error")
    return {
        "success": data["success"],
        "stdout": data["stdout"],
        "stderr": data["stderr"],
        "figures": [],
        "images": images,
        "dataframe": df,
        "dataframes": [df] if df is not None else [],
        "namespace": {},
        "error": error if isinstance(error, str) else None,
    }


def _allow_local_fallback() -> bool:
    """원격 러너 미설정 시 앱 내 직접 실행(비공개·신뢰 사용자용) 허용 여부를 반환합니다."""
    env_val = os.environ.get("CODESTUDY_ALLOW_LOCAL_EXEC", "").strip().lower()
    if env_val in ("1", "true", "yes", "on"):
        return True
    secret_val = _secret("allow_local")
    if isinstance(secret_val, bool):
        return secret_val
    if isinstance(secret_val, str):
        return secret_val.strip().lower() in ("1", "true", "yes", "on")
    return False


def _run_local_fallback(code: str, setup_code: str = "", data_dir: str = "") -> Dict[str, Any]:
    """원격 러너가 없을 때 modules.python_runner로 실행하고 원격 러너와 같은 결과 형식으로 변환합니다."""
    import io
    from modules.python_runner import run_python_code

    res = run_python_code(code, setup_code=setup_code, data_dir=data_dir)
    images = []
    for fig in res.get("figures") or []:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight")
        images.append(buf.getvalue())
    df = res.get("dataframe")
    return {
        "success": bool(res.get("success")),
        "stdout": res.get("stdout") or "",
        "stderr": res.get("stderr") or "",
        "figures": [],
        "images": images,
        "dataframe": df,
        "dataframes": res.get("dataframes") or ([df] if df is not None else []),
        "namespace": {},
        "error": res.get("error"),
    }


def _failure(message: str) -> Dict[str, Any]:
    return {"success": False, "stdout": "", "stderr": "", "figures": [], "images": [],
            "dataframe": None, "dataframes": [], "namespace": {}, "error": message}


def run_learner_code(code: str, setup_code: str = "", data_dir: str = "") -> Dict[str, Any]:
    """원격 러너에서 실행하고 run_python_code 와 같은 결과 dict 를 반환합니다.

    원격 러너가 미설정이고 allow_local 이 허용된 경우에만 앱 내 직접 실행으로 폴백합니다.
    """
    has_url = bool((os.environ.get("CODESTUDY_RUNNER_URL") or _secret("url") or "").strip())
    has_token = bool((os.environ.get("CODESTUDY_RUNNER_TOKEN") or _secret("token") or "").strip())
    if not has_url and not has_token and _allow_local_fallback():
        return _run_local_fallback(code, setup_code=setup_code, data_dir=data_dir)
    try:
        url, token = get_config()
        body = {"code": code, "setup_code": setup_code, "files": collect_files(data_dir)}
        return _to_result(_post(url, token, body))
    except RunnerError as e:
        return _failure(str(e))

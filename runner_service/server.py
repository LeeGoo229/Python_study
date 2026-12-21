"""Code Study 파이썬 실행 서비스(호스트 API). 요청마다 격리된 Docker 컨테이너에서 worker.py 를 실행합니다.

실행: CODESTUDY_RUNNER_TOKEN=<32자 이상> python runner_service/server.py   (설정은 README 참고)
이 프로세스는 학습자 코드를 직접 실행하지 않고, DB 등 앱 secrets 를 갖지 않는 전용 호스트에서 돌려야 합니다.
"""

import base64
import binascii
import hmac
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_BODY = 8 * 1024 * 1024
MAX_CODE = 100_000
MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 20, 3 * 1024 * 1024, 5 * 1024 * 1024
MAX_RESULT = 16 * 1024 * 1024  # 컨테이너 stdout 에서 읽는 최대 바이트
LOOPBACK = {"127.0.0.1", "::1", "localhost"}
_IMAGE_RE = re.compile(r"^[a-z0-9][a-z0-9._/:@-]{0,199}$")


def _env_int(name, default):
    return int(os.environ.get(name, default))


TIMEOUT = _env_int("CODESTUDY_RUNNER_TIMEOUT", 20)
MAX_CONCURRENT = _env_int("CODESTUDY_RUNNER_MAX_CONCURRENT", 2)
RATE_PER_MIN = _env_int("CODESTUDY_RUNNER_RATE_PER_MIN", 30)
IMAGE = os.environ.get("CODESTUDY_RUNNER_IMAGE", "codestudy-python-runner:latest")

_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
_hits, _hits_lock = deque(), threading.Lock()


def safe_name(name):
    """worker 에 만들 파일 이름: 경로 구분자·숨김 파일·제어문자 금지."""
    return (
        isinstance(name, str)
        and 0 < len(name) <= 100
        and not name.startswith(".")
        and not any(c in name for c in '/\\\0')
        and name.isprintable()
    )


def validate(payload):
    """요청 JSON 을 검증해 worker 입력({code, setup_code, files})으로 만듭니다. 위반 시 ValueError."""
    if not isinstance(payload, dict):
        raise ValueError("JSON 객체가 필요합니다.")
    code, setup = payload.get("code"), payload.get("setup_code", "")
    if not isinstance(code, str) or not isinstance(setup, str):
        raise ValueError("code/setup_code 는 문자열이어야 합니다.")
    if len(code) > MAX_CODE or len(setup) > MAX_CODE:
        raise ValueError("코드가 너무 깁니다.")
    files = payload.get("files", {})
    if not isinstance(files, dict) or len(files) > MAX_FILES:
        raise ValueError("files 형식 또는 개수 오류")
    total = 0
    for name, b64 in files.items():
        if not safe_name(name) or not isinstance(b64, str):
            raise ValueError("허용되지 않는 파일 이름/내용")
        try:
            size = len(base64.b64decode(b64, validate=True))
        except (binascii.Error, ValueError):
            raise ValueError("base64 오류")
        total += size
        if size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
            raise ValueError("파일 크기 제한 초과")
    return {"code": code, "setup_code": setup, "files": files}


def docker_cmd(name, image=IMAGE):
    """학습자 컨테이너 실행 명령. 네트워크·볼륨·소켓·환경변수 없음, 읽기 전용 루트."""
    if not _IMAGE_RE.match(image):
        raise ValueError("잘못된 이미지 이름")
    tmpfs = "rw,noexec,nosuid,nodev,size=64m,uid=65534,gid=65534,mode=0700"
    return [
        "docker", "run", "--rm", "-i", "--pull", "never", "--name", name,
        "--network", "none", "--read-only", "--user", "65534:65534",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--pids-limit", "128", "--memory", "512m", "--memory-swap", "512m", "--cpus", "1",
        "--ulimit", "nofile=256:256",
        "--tmpfs", f"/tmp:{tmpfs}", "--tmpfs", f"/work:{tmpfs}",
        "-e", "HOME=/tmp", "-e", "MPLCONFIGDIR=/tmp/mpl",
        "-w", "/work", image,
    ]


def _docker_env():
    # 토큰 등 서버 환경변수를 docker CLI 에 넘기지 않는다.
    keep = ("PATH", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG", "HOME")
    return {k: os.environ[k] for k in keep if k in os.environ}


def run_in_container(worker_input):
    """컨테이너를 실행하고 정제된 결과 dict 를 반환합니다. 시간/출력 초과 시 컨테이너를 강제 삭제."""
    name = "csr-" + secrets.token_hex(8)
    proc = subprocess.Popen(
        docker_cmd(name), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, env=_docker_env(),
    )

    def kill():
        subprocess.run(["docker", "rm", "-f", name], env=_docker_env(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)

    expired = threading.Event()
    timer = threading.Timer(TIMEOUT, lambda: (expired.set(), kill()))
    timer.start()

    def feed():
        try:
            proc.stdin.write(json.dumps(worker_input).encode())
            proc.stdin.close()
        except OSError:
            pass

    threading.Thread(target=feed, daemon=True).start()
    try:
        raw = proc.stdout.read(MAX_RESULT + 1)
        too_big = len(raw) > MAX_RESULT
        if too_big:
            kill()
        proc.wait(timeout=15)
    finally:
        timer.cancel()
        proc.stdout.close()
    if too_big:
        return _fail("출력이 너무 큽니다.")
    try:
        return clean(json.loads(raw))
    except ValueError:
        print(f"worker 결과 없음 (docker exit={proc.returncode})", file=sys.stderr)
        return _fail(f"실행 시간 {TIMEOUT}초를 초과했습니다." if expired.is_set()
                     else "실행 환경 오류가 발생했습니다.")


def _fail(msg):
    return {"success": False, "stdout": "", "stderr": "", "error": msg, "dataframe": None, "images": []}


def clean(res):
    """worker 출력(학습자 코드가 위조 가능)을 허용 키·타입만 남겨 정제."""
    if not isinstance(res, dict):
        raise ValueError("bad result")
    df = res.get("dataframe")
    if df is not None and not (isinstance(df, dict) and isinstance(df.get("columns"), list)
                               and isinstance(df.get("rows"), list)):
        df = None
    imgs = res.get("images")
    imgs = [i for i in imgs if isinstance(i, str)][:10] if isinstance(imgs, list) else []
    err = res.get("error")
    return {
        "success": res.get("success") is True,
        "stdout": str(res.get("stdout", ""))[:100_000],
        "stderr": str(res.get("stderr", ""))[:100_000],
        "error": err if isinstance(err, str) else None,
        "dataframe": df,
        "images": imgs,
    }


def _rate_ok():
    now = time.monotonic()
    with _hits_lock:
        while _hits and now - _hits[0] > 60:
            _hits.popleft()
        if len(_hits) >= RATE_PER_MIN:
            return False
        _hits.append(now)
        return True


class Handler(BaseHTTPRequestHandler):
    token = ""
    server_version = "CodeStudyRunner"
    timeout = 30  # 느린 클라이언트가 스레드를 붙잡지 못하게 소켓 타임아웃

    def _send(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._send(200, {"ok": True}) if self.path == "/health" else self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/run":
            return self._send(404, {"error": "not found"})
        auth = self.headers.get("Authorization", "")
        if not hmac.compare_digest(auth.encode(), f"Bearer {self.token}".encode()):
            return self._send(401, {"error": "unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self._send(411, {"error": "Content-Length required"})
        if not 0 < length <= MAX_BODY:
            return self._send(413, {"error": "body too large"})
        try:
            worker_input = validate(json.loads(self.rfile.read(length)))
        except ValueError as e:  # JSONDecodeError 포함
            return self._send(400, {"error": str(e)})
        if not _rate_ok():
            return self._send(429, {"error": "rate limit"})
        if not _slots.acquire(blocking=False):
            return self._send(429, {"error": "busy"})
        try:
            self._send(200, run_in_container(worker_input))
        except Exception as e:
            print(f"run failed: {type(e).__name__}", file=sys.stderr)
            self._send(500, {"error": "runner failure"})
        finally:
            _slots.release()

    def log_message(self, fmt, *args):  # 기본 로그에 Authorization 은 없지만 최소 정보만 남긴다
        print(f"{self.address_string()} {fmt % args}", file=sys.stderr)


def main():
    token = os.environ.get("CODESTUDY_RUNNER_TOKEN", "")
    if len(token) < 32:
        sys.exit("CODESTUDY_RUNNER_TOKEN(32자 이상)이 필요합니다.")
    host = os.environ.get("CODESTUDY_RUNNER_HOST", "127.0.0.1")
    port = _env_int("CODESTUDY_RUNNER_PORT", 8765)
    cert, key = os.environ.get("CODESTUDY_RUNNER_TLS_CERT"), os.environ.get("CODESTUDY_RUNNER_TLS_KEY")
    if host not in LOOPBACK and not cert and os.environ.get("CODESTUDY_RUNNER_BEHIND_TLS_PROXY") != "1":
        sys.exit("loopback 이 아닌 주소는 TLS(CODESTUDY_RUNNER_TLS_CERT/KEY) 또는 "
                 "TLS 프록시 뒤 운영(CODESTUDY_RUNNER_BEHIND_TLS_PROXY=1)이 필요합니다.")
    Handler.token = token
    httpd = ThreadingHTTPServer((host, port), Handler)
    if cert:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    print(f"runner listening on {host}:{port} (image={IMAGE})", file=sys.stderr)
    httpd.serve_forever()


if __name__ == "__main__":
    main()

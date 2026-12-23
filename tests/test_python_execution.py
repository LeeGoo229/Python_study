"""원격 파이썬 실행 커넥터(modules/python_execution)와 러너 서비스(runner_service) 테스트.

Docker 는 사용하지 않습니다. docker 명령은 구성(플래그)만 검증하고, 서비스 전체 흐름은
docker_cmd 를 로컬 `python worker.py` 로 대체해 확인합니다(격리 검증이 아님).
"""

import base64
import json
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "runner_service"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import server  # runner_service/server.py
from modules import python_execution as pe

TOKEN = "t" * 40


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("CODESTUDY_RUNNER_URL", raising=False)
    monkeypatch.delenv("CODESTUDY_RUNNER_TOKEN", raising=False)
    monkeypatch.delenv("CODESTUDY_ALLOW_LOCAL_EXEC", raising=False)
    monkeypatch.setattr(pe, "_secret", lambda key: None)


@pytest.fixture
def live(monkeypatch, tmp_path):
    """loopback 에 실제 러너 HTTP 서버를 띄우고, 컨테이너 대신 로컬 worker 프로세스를 사용."""
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setattr(server, "docker_cmd", lambda name, image=None: [sys.executable, str(ROOT / "runner_service" / "worker.py")])
    monkeypatch.setattr(server, "_docker_env", lambda: {
        "PYTHONPATH": str(ROOT / "modules"), "RUNNER_WORK_DIR": str(work), "MPLBACKEND": "Agg",
        "PATH": "/usr/bin:/bin",
    })
    monkeypatch.setattr(server, "_hits", server.deque())
    server.Handler.token = TOKEN
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setenv("CODESTUDY_RUNNER_URL", f"http://127.0.0.1:{httpd.server_address[1]}")
    monkeypatch.setenv("CODESTUDY_RUNNER_TOKEN", TOKEN)
    yield httpd
    httpd.shutdown()
    httpd.server_close()


# ---------- 커넥터: 설정 ----------

def test_missing_config_fails_closed_without_executing(monkeypatch):
    res = pe.run_learner_code("open('/tmp/csr_should_not_exist','w')")
    assert res["success"] is False and "CODESTUDY_RUNNER_URL" in res["error"]
    assert not Path("/tmp/csr_should_not_exist").exists()
    assert res["figures"] == [] and res["images"] == []


@pytest.mark.parametrize("url", ["http://example.com", "ftp://x", "https://u:p@example.com", "example.com"])
def test_insecure_or_malformed_url_rejected(monkeypatch, url):
    monkeypatch.setenv("CODESTUDY_RUNNER_URL", url)
    monkeypatch.setenv("CODESTUDY_RUNNER_TOKEN", TOKEN)
    assert pe.run_learner_code("1")["success"] is False


def test_https_and_loopback_http_accepted(monkeypatch):
    monkeypatch.setenv("CODESTUDY_RUNNER_TOKEN", TOKEN)
    for url in ("https://runner.example.com/", "http://127.0.0.1:8765", "http://localhost:1"):
        monkeypatch.setenv("CODESTUDY_RUNNER_URL", url)
        assert pe.get_config()[0] == url.rstrip("/")


def test_secrets_fallback(monkeypatch):
    monkeypatch.setattr(pe, "_secret", {"url": "https://r.example.com", "token": "abc"}.get)
    assert pe.get_config() == ("https://r.example.com", "abc")


# ---------- 커넥터: 데이터 파일 ----------

def test_collect_files_only_regular_direct_files(tmp_path):
    (tmp_path / "a.csv").write_text("x\n1\n")
    (tmp_path / ".hidden").write_text("no")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "n.csv").write_text("no")
    secret = tmp_path.parent / "outside_secret.txt"
    secret.write_text("secret")
    (tmp_path / "link.csv").symlink_to(secret)
    files = pe.collect_files(str(tmp_path))
    assert list(files) == ["a.csv"]
    assert base64.b64decode(files["a.csv"]) == b"x\n1\n"


def test_symlinked_data_dir_rejected(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "ln").symlink_to(real)
    res = pe.run_learner_code("1", data_dir=str(tmp_path / "ln"))
    assert res["success"] is False
    with pytest.raises(pe.RunnerError):
        pe.collect_files(str(tmp_path / "ln"))


def test_collect_files_limits(tmp_path, monkeypatch):
    monkeypatch.setattr(pe, "MAX_FILES", 2)
    for i in range(3):
        (tmp_path / f"{i}.csv").write_text("x")
    with pytest.raises(pe.RunnerError):
        pe.collect_files(str(tmp_path))
    monkeypatch.setattr(pe, "MAX_FILES", 20)
    monkeypatch.setattr(pe, "MAX_FILE_BYTES", 0)
    with pytest.raises(pe.RunnerError):
        pe.collect_files(str(tmp_path))


def test_missing_or_empty_data_dir():
    assert pe.collect_files("") == {} and pe.collect_files("/nonexistent/csr") == {}


# ---------- 커넥터: 응답 검증 ----------

@pytest.mark.parametrize("bad", [
    {}, {"success": "yes", "stdout": "", "stderr": ""},
    {"success": True, "stdout": "", "stderr": "", "images": ["!!notb64"]},
    {"success": True, "stdout": "", "stderr": "", "dataframe": {"columns": 1}},
])
def test_malformed_response_rejected(bad):
    with pytest.raises(pe.RunnerError):
        pe._to_result(bad)


def test_response_to_result_shape():
    res = pe._to_result({"success": True, "stdout": "hi", "stderr": "", "error": None,
                         "images": [base64.b64encode(b"PNG").decode()],
                         "dataframe": {"columns": ["a"], "rows": [[1], [2]]}})
    assert res["images"] == [b"PNG"] and res["figures"] == []
    assert list(res["dataframe"].columns) == ["a"] and len(res["dataframe"]) == 2


def test_non_json_and_oversize_response(monkeypatch, live):
    class H(server.Handler):
        body = b"not json"

        def do_POST(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(self.body)))
            self.end_headers()
            self.wfile.write(self.body)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("CODESTUDY_RUNNER_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    assert "해석" in pe.run_learner_code("1")["error"]
    monkeypatch.setattr(pe, "MAX_RESPONSE", 4)
    assert "너무 큽니다" in pe.run_learner_code("1")["error"]
    srv.shutdown()
    srv.server_close()


def test_unreachable_service_message_has_no_token(monkeypatch):
    monkeypatch.setenv("CODESTUDY_RUNNER_URL", "http://127.0.0.1:1")
    monkeypatch.setenv("CODESTUDY_RUNNER_TOKEN", TOKEN)
    res = pe.run_learner_code("1")
    assert res["success"] is False and TOKEN not in json.dumps(res)


# ---------- 서비스: 검증·인증·제한 ----------

def test_validate_rejects_bad_payloads():
    ok = base64.b64encode(b"x").decode()
    for bad in (
        [], {"code": 1}, {"code": "x" * (server.MAX_CODE + 1)},
        {"code": "1", "files": {"../etc/passwd": ok}}, {"code": "1", "files": {"/abs": ok}},
        {"code": "1", "files": {"a\\b": ok}}, {"code": "1", "files": {".env": ok}},
        {"code": "1", "files": {"a.csv": "***"}},
        {"code": "1", "files": {f"{i}.csv": ok for i in range(server.MAX_FILES + 1)}},
        {"code": "1", "files": {"a.csv": base64.b64encode(b"x" * (server.MAX_FILE_BYTES + 1)).decode()}},
    ):
        with pytest.raises(ValueError):
            server.validate(bad)
    assert server.validate({"code": "1", "files": {"한글.csv": ok}})["files"]


def test_docker_command_constraints():
    cmd = server.docker_cmd("csr-x", "img:1")
    joined = " ".join(cmd)
    for needle in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges", "--pids-limit",
                   "--memory ", "--cpus", "--user 65534:65534", "--pull never", "--rm", "/work:rw,noexec"):
        assert needle in joined
    for forbidden in ("-v ", "--volume", "--mount", "docker.sock", "--privileged", "--network host",
                      "--cap-add", "--env-file", "SECRET", "TOKEN"):
        assert forbidden not in joined
    assert [cmd[i + 1] for i, c in enumerate(cmd) if c == "-e"] == ["HOME=/tmp", "MPLCONFIGDIR=/tmp/mpl"]
    assert cmd[-1] == "img:1"
    with pytest.raises(ValueError):
        server.docker_cmd("n", "img --privileged")


def test_docker_env_does_not_forward_token(monkeypatch):
    monkeypatch.setenv("CODESTUDY_RUNNER_TOKEN", TOKEN)
    monkeypatch.setenv("DATABASE_URL", "postgres://secret")
    assert not {"CODESTUDY_RUNNER_TOKEN", "DATABASE_URL"} & set(server._docker_env())


def test_clean_filters_forged_output():
    res = server.clean({"success": 1, "stdout": "x" * 10**6, "evil": "k", "images": [1, "a"], "dataframe": "no"})
    assert res["success"] is False and len(res["stdout"]) == 100_000
    assert "evil" not in res and res["images"] == ["a"] and res["dataframe"] is None


def _raw_post(live, headers, body=b"{}"):
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{live.server_address[1]}/run", data=body, headers=headers)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def test_token_enforced(live):
    assert _raw_post(live, {}) == 401
    assert _raw_post(live, {"Authorization": "Bearer wrong"}) == 401
    assert _raw_post(live, {"Authorization": f"Bearer {TOKEN}"}, b"not json") == 400
    assert _raw_post(live, {"Authorization": f"Bearer {TOKEN}"}, b'{"code": 5}') == 400


def test_body_limit(live, monkeypatch):
    monkeypatch.setattr(server, "MAX_BODY", 10)
    assert _raw_post(live, {"Authorization": f"Bearer {TOKEN}"}, b"x" * 11) == 413


def test_concurrency_and_rate_limit(live, monkeypatch):
    auth = {"Authorization": f"Bearer {TOKEN}"}
    body = b'{"code": "1"}'
    monkeypatch.setattr(server, "_slots", type("S", (), {"acquire": lambda s, blocking: False, "release": lambda s: None})())
    assert _raw_post(live, auth, body) == 429
    monkeypatch.setattr(server, "RATE_PER_MIN", 0)
    assert _raw_post(live, auth, body) == 429


# ---------- 전체 흐름 (로컬 worker, Docker 아님) ----------

def test_end_to_end_with_local_worker(live, tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "s.csv").write_text("a,b\n1,2\n3,4\n")
    code = (
        "import pandas as pd, matplotlib.pyplot as plt\n"
        "df = pd.read_csv(DATA_DIR / 's.csv')\nprint('rows', len(df))\n"
        "plt.plot(df['a'])\ndf"
    )
    res = pe.run_learner_code(code, data_dir=str(data))
    assert res["success"], res["error"]
    assert "rows 2" in res["stdout"]
    assert list(res["dataframe"].columns) == ["a", "b"]
    assert res["images"] and res["images"][0].startswith(b"\x89PNG") and res["figures"] == []


def test_end_to_end_error_and_systemexit(live):
    res = pe.run_learner_code("1/0")
    assert res["success"] is False and "ZeroDivisionError" in res["error"]
    res = pe.run_learner_code("raise SystemExit(3)")
    assert res["success"] is False


def test_worker_never_receives_host_paths(live, tmp_path):
    host = tmp_path / "hostdata_unique"
    host.mkdir()
    (host / "d.csv").write_text("x")
    res = pe.run_learner_code("print(DATA_DIR)", data_dir=str(host))
    assert res["success"] and "hostdata_unique" not in res["stdout"] and res["stdout"].strip().endswith("/data")


# ---------- opt-in 앱 내 직접 실행 폴백 (비공개·신뢰 사용자용) ----------

def test_local_fallback_executes_when_opted_in(monkeypatch, tmp_path):
    monkeypatch.setenv("CODESTUDY_ALLOW_LOCAL_EXEC", "1")
    data = tmp_path / "data"
    data.mkdir()
    (data / "s.csv").write_text("a,b\n1,2\n3,4\n")
    code = (
        "import pandas as pd, matplotlib.pyplot as plt\n"
        "df = pd.read_csv(DATA_DIR / 's.csv')\nprint('rows', len(df))\n"
        "plt.plot(df['a'])\ndf"
    )
    res = pe.run_learner_code(code, data_dir=str(data))
    assert res["success"], res["error"]
    assert "rows 2" in res["stdout"]
    assert list(res["dataframe"].columns) == ["a", "b"]
    assert res["images"] and res["images"][0].startswith(b"\x89PNG") and res["figures"] == []


def test_local_fallback_via_secrets(monkeypatch):
    monkeypatch.setattr(pe, "_secret", {"allow_local": True}.get)
    res = pe.run_learner_code("1/0")
    assert res["success"] is False and "ZeroDivisionError" in res["error"]

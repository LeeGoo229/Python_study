"""Optional real Docker integration: run the built Code Study worker image."""
import os
from pathlib import Path
import subprocess

import pytest

from modules.python_execution import collect_files
from runner_service import server


@pytest.mark.skipif(not os.environ.get("TEST_CODESTUDY_DOCKER_CONTEXT"), reason="실제 테스트용 Docker context 필요")
def test_real_worker_files_ml_and_isolation(monkeypatch):
    context = os.environ["TEST_CODESTUDY_DOCKER_CONTEXT"]
    monkeypatch.setenv("DOCKER_CONTEXT", context)
    monkeypatch.setattr(server, "TIMEOUT", 15)
    root = Path(__file__).resolve().parent.parent
    payload = collect_files(str(root / "Study_Python/[4] Statistics/data"))
    def execute(code, files=None):
        return server.run_in_container({"code": code, "setup_code": "", "files": files or {}})
    result = execute("import pandas as pd\ndata = pd.read_csv('data/Study.공유.csv')\nprint(data.shape)\ndata.head(2)", payload)
    assert result["success"], result["error"]
    assert result["dataframe"]["rows"]
    result = execute("import numpy, pandas, scipy, sklearn, statsmodels, xgboost, lightgbm\nprint('ok')")
    assert result["success"], result["error"]
    result = execute("""import os, socket, pathlib
assert os.getuid() == 65534
assert 'CODESTUDY_RUNNER_TOKEN' not in os.environ and 'CODESTUDY_AUTH_DSN' not in os.environ
try:
    pathlib.Path('/etc/codestudy-probe').write_text('x')
    raise AssertionError('root filesystem writable')
except OSError:
    pass
try:
    socket.create_connection(('1.1.1.1', 443), timeout=1)
    raise AssertionError('external network allowed')
except OSError:
    pass
print('isolated')""")
    assert result["success"], result["error"]
    assert not execute("while True: pass")["success"]
    assert not execute("x = bytearray(800 * 1024 * 1024)")["success"]
    remaining = subprocess.check_output(["docker", "--context", context, "ps", "-aq", "--filter", "name=csr-"]).strip()
    assert not remaining

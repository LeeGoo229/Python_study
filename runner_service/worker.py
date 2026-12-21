"""컨테이너 안에서 실행되는 워커. stdin JSON 하나를 읽고 stdout에 결과 JSON 하나를 씁니다.

입력: {"code": str, "setup_code": str, "files": {이름: base64}}
기존 modules/python_runner.py(이미지에 같이 복사됨)의 실행 로직을 그대로 재사용합니다.
"""

import base64
import io
import json
import os
import sys
import traceback
from pathlib import Path

import python_runner

WORK = Path(os.environ.get("RUNNER_WORK_DIR", "/work"))
MAX_TEXT = 100_000  # stdout/stderr/error 각각 최대 글자 수
MAX_ROWS, MAX_COLS = 200, 50
MAX_IMAGES = 10


def _clip(text):
    text = text or ""
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT] + "\n...(출력이 잘렸습니다)"


def _frame(obj):
    """pandas 객체 -> {"columns": [...], "rows": [[...]], "truncated": bool} (JSON 안전)."""
    if obj is None:
        return None
    if type(obj).__name__ == "Series":
        obj = obj.to_frame()
    cut = obj.iloc[:MAX_ROWS, :MAX_COLS]
    data = json.loads(cut.to_json(orient="split", date_format="iso", default_handler=str))
    return {
        "columns": [str(c) for c in data["columns"]],
        "rows": data["data"],
        "truncated": obj.shape[0] > MAX_ROWS or obj.shape[1] > MAX_COLS,
    }


def _images(figures):
    out = []
    for fig in figures[:MAX_IMAGES]:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, bbox_inches="tight")
        out.append(base64.b64encode(buf.getvalue()).decode("ascii"))
    return out


def main():
    req = json.load(sys.stdin)
    data_dir = ""
    if req.get("files"):
        d = WORK / "data"
        d.mkdir(parents=True, exist_ok=True)
        for name, b64 in req["files"].items():
            if "/" in name or "\\" in name or name in ("", ".", ".."):
                raise ValueError("invalid file name")
            (d / name).write_bytes(base64.b64decode(b64))
        data_dir = str(d)
    os.chdir(WORK)

    try:
        res = python_runner.run_python_code(
            code=req["code"], setup_code=req.get("setup_code", ""), data_dir=data_dir
        )
        out = {
            "success": res["success"],
            "stdout": _clip(res["stdout"]),
            "stderr": _clip(res["stderr"]),
            "error": _clip(res["error"]) if res["error"] else None,
            "dataframe": _frame(res["dataframe"]),
            "images": _images(res["figures"]),
        }
    except BaseException:  # 사용자 코드의 SystemExit 등도 결과 JSON으로 돌려준다
        out = {"success": False, "stdout": "", "stderr": "", "dataframe": None, "images": [],
               "error": _clip(traceback.format_exc())}
    sys.__stdout__.write(json.dumps(out, ensure_ascii=False))
    sys.__stdout__.flush()


if __name__ == "__main__":
    main()

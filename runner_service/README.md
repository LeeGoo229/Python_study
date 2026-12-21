# Code Study 파이썬 실행 서비스

학습자 코드를 앱(Streamlit) 프로세스가 아니라 **별도 호스트의 일회용 Docker 컨테이너**에서 실행합니다.
앱 쪽은 `modules/python_execution.py`의 `run_learner_code(code, setup_code="", data_dir="")`만 호출합니다.

```
Streamlit 앱 --HTTPS+Bearer--> runner_service/server.py (호스트) --docker run--> 컨테이너(worker.py)
```

## 인터페이스

`run_learner_code()` 는 기존 `run_python_code` 와 같은 키(`success, stdout, stderr, dataframe, dataframes, figures, error, namespace`)를 반환합니다.
차이: `dataframe` 은 최대 200행×50열로 잘린 `pandas.DataFrame`, `figures` 는 항상 `[]`, 차트는 **`images`(PNG bytes 목록)** 로 옵니다.
앱은 `st.image(img)`로 차트를 표시합니다. `namespace` 는 항상 `{}` 이므로 셀 간 변수 유지는 되지 않습니다.

## 앱 설정 (둘 중 하나, 환경변수 우선)

- 환경변수 `CODESTUDY_RUNNER_URL`, `CODESTUDY_RUNNER_TOKEN`
- 또는 `.streamlit/secrets.toml`
  ```toml
  [python_runner]
  url = "https://runner.example.com"
  token = "..."
  ```

URL은 HTTPS여야 합니다(loopback 의 HTTP 만 테스트용 허용). 설정이 없으면 **실행하지 않고** 한국어 안내를 반환합니다(앱 내 실행 폴백 없음).

## 러너 호스트 시작

1. 이미지 빌드(저장소 루트): `docker build -f runner_service/Dockerfile -t codestudy-python-runner:latest .`
   (`Dockerfile.dockerignore` 가 컨텍스트를 `requirements.txt`·`python_runner.py`·`worker.py` 3개로 제한 — secrets 유입 없음. `streamlit*` 은 이미지에서 제외)
2. 서비스 시작 — **DB 자격증명이 없는 전용 호스트/계정**에서:
   ```
   export CODESTUDY_RUNNER_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')"
   python runner_service/server.py          # 기본 127.0.0.1:8765, 표준 라이브러리만 사용
   ```
3. 외부 공개: 앞단에 TLS 프록시를 두고 `CODESTUDY_RUNNER_HOST=0.0.0.0 CODESTUDY_RUNNER_BEHIND_TLS_PROXY=1`,
   또는 `CODESTUDY_RUNNER_TLS_CERT/KEY` 로 직접 TLS. TLS 없이 loopback 이 아닌 주소에 바인딩하면 기동을 거부합니다.

선택 환경변수: `CODESTUDY_RUNNER_PORT`, `_TIMEOUT`(기본 20초), `_MAX_CONCURRENT`(2), `_RATE_PER_MIN`(30), `_IMAGE`.

## 보안 구성

- 컨테이너: `--network none --read-only --user 65534 --cap-drop ALL --security-opt no-new-privileges --pids-limit 128 --memory 512m --cpus 1 --pull never`, `/tmp`·`/work` 는 UID/GID 65534 소유의 noexec tmpfs(각 64MB), 볼륨·Docker 소켓·호스트 환경변수 없음. 입력은 stdin JSON 으로만 전달(데이터 파일은 base64 → `/work/data`).
- 서버: Bearer 토큰 상수시간 비교, 본문 8MiB·코드 10만자·파일 20개/3MiB/합계 5MiB 제한, 파일명 검증(경로 구분자·숨김 파일 금지), 분당 요청 수·동시 실행 제한(초과 시 429), 시간 초과 시 `docker rm -f`, 결과 16MiB 상한, 응답 키·타입 정제. docker CLI 에는 토큰 등 서버 환경변수를 넘기지 않음.
- 커넥터: 리다이렉트 금지, 응답 크기·형식 검증, 오류 메시지에 URL·토큰 미포함, `data_dir` 직속 일반 파일만 전송(심볼릭 링크·하위 폴더·숨김 파일 제외, 호스트 경로 미전송).

## 한계

- macOS의 독립 Colima Linux VM에서 Docker 이미지를 빌드하고 정상 실행, 실습 데이터 읽기, pandas 결과·차트 PNG, LightGBM·XGBoost 로딩, 네트워크·호스트 경로·비밀 환경변수 차단, 15초 시간 제한과 512MiB 메모리 제한 및 컨테이너 정리를 확인했습니다. 재검증은 `TEST_CODESTUDY_DOCKER_CONTEXT=<테스트 context> pytest tests/test_runner_live.py`로 수행합니다. 운영 호스트에서도 동일한 이미지와 제한·접속 설정을 검증합니다.
- 결과는 컨테이너 stdout 로 돌아오므로 학습자 코드가 자기 결과 JSON 을 위조할 수 있습니다(자기 화면만 영향, 서버가 키·타입 정제). 공격 표면 감소를 위해 gVisor 등 강화 런타임(`--runtime`) 도입을 권장합니다.
- 컨테이너 시작 지연(~1초 이상), 셀 간 상태 유지 불가, 사용자별 한도 없음(전역 한도만), 단일 호스트 전용.
- 앱 실습은 `run_learner_code`와 `images`를 사용합니다. 실제 Docker 실행 서비스 URL과 토큰이 설정되어야 코드 실습이 활성화됩니다.

# Sever 실행 파일 안내 (2026-12-21 / v3.0 / 3.0.0 기준)

| 경로 | 용도 |
| --- | --- |
| `app.py`, `modules/platform_ui.py` | Streamlit 시작점 및 Python·SQL·통계학 공부실/실습실 UI |
| `modules/account_store.py`, `modules/account_ui.py`, `modules/db_config.py` | PostgreSQL 학습자 계정·진도·퀴즈 이력·관리자 |
| `modules/postgres_runner.py`, `modules/sql_study.py` | 로그인 학습자 PostgreSQL 임시 스키마 SQL 실습 및 공부실 이론 |
| `modules/python_execution.py`, `runner_service/` | Docker 기반 원격 격리 코드 실행 커넥터·실행 서비스 |
| [`v3.0_배포_설정.md`](v3.0_배포_설정.md) | PostgreSQL 역할 및 Streamlit Secrets 설정·배포 안내 |
| `requirements.txt` | `scikit-learn>=1.3.0`, `mlxtend>=0.23.0`, `xgboost>=2.0.0`, `lightgbm>=4.0.0`, `networkx>=3.0`, `statsmodels>=0.15.0,<0.16`, psycopg, pglast, Argon2id 및 Streamlit 1.67 이상을 포함한 실행 의존성 |
| `modules/notebook_loader.py` | 교재 카탈로그(82개 실습 단원 + Reference 1개 = 총 83항목), 버전별 매니페스트 필터링 및 노트북 로더 |
| `운영문서/release_manifest.json` | 릴리즈 버전(`v1.0`~`v3.0`)별 단원 필터링 및 버전 설명 문서 매핑 매니페스트 |
| `modules/python_runner.py` | 별도 격리 worker에서 파이썬 실습 실행 |
| `modules/sql_runner.py` | SQL 실습 실행 (`SQL_CURRICULUM` 1~10번: 기초, CTE·윈도우 함수, 거래 분석 및 JOIN 검증, DuckDB/SQLite 호환) |
| `modules/diff_viewer.py` | 풀이·답안 비교 |
| `modules/quiz_manager.py` | 개념 퀴즈 v2 필터링(버전 `v1.0`~`v3.0`·난이도 `easy`/`medium`/`hard`), 5문제 랜덤 추출 및 유연한 채점 엔진 |
| `modules/quiz_bank/` | 개념 퀴즈 Bank (기존 750문항 + v2.0 신규 50문항, 총 800문항) |
| `tests/test_quiz_and_app.py`, `tests/test_release_v20.py` | 퀴즈 채점, 신규 교재·답안 실행, SQL 및 Streamlit AppTest UI 통합 테스트 |
| `README.md` | 앱 구조, Drive 동기화 및 실행 안내 |

## 데이터 및 교재 배치 안내

- Google Drive `3_Learning/KANT`를 과정 자료의 공식 원본으로 사용합니다. 배포 저장소에는 `app.py`와 같은 위치에 `Study_Python`(카탈로그 이론·실습 164개), `Study_Python_Answer`(모범 답안 82개), `Study_SQL`을 배치합니다.
- 신규 시계열 단원의 공식 데이터 `AirPassengers.csv`, `temp_mean_g.csv`는 `Study_Python/[9] Time_Series/data/`에 배치합니다. 신규 프로덕트 분석·이탈 예측·Streamlit 단원은 자체 합성 데이터로 실습합니다.
- 기초통계 통합 프로젝트 및 Lv2 추론통계 데이터는 `Study_Python/[4] Statistics/data/`(`online_shopping_customer_data.csv`, `온라인 쇼핑몰 고객 구매 데이터 컬럼정의서.docx`, `01_education_program.csv`, `02_advertising_sales.csv`, `03_ab_test.csv`, `Study.공유.csv`) 경로에 둡니다.
- CH.2 SQL 쿼리 최적화·윈도우 함수 실습 원본은 `Study_SQL/[3] SQL_Query_Optimization/`(`Lv2_SQL_1207_Query_Optimization.sql`, `Lv2_SQL_1208_Window_Explain_Comprehensive.sql`, `Lv2_SQL_1208_Query_Optimization_Results.ipynb`) 경로에 둡니다.
- 머신러닝 실습 데이터는 `Study_Python/[7] Machine_Learning/data/`(`house.price.csv`, `Study.공유.csv`, `Pinocchio.txt`, `Mall_Customers.csv`, `hr_data.csv`, `전자상거래_고객구매_데이터.csv`, `전자상거래_고객구매_전처리완료.csv`, `전자상거래_고객구매_컬럼정의서.docx`) 경로에 둡니다.
- 모델 평가 실습 데이터는 `Study_Python/[8] Model_Evaluation/data/titanic.csv` 경로에 로컬 캐시로 두며, 파일이 없을 경우 `sns.load_dataset('titanic')` fallback으로 로드합니다.
- 신용 데이터 전처리 실습(`Lv1_Python_1117_Data_Pre_processing_TASK`)과 California Housing 이론 예제의 최초 데이터 로드에는 인터넷 연결이 필요합니다.

## 로컬 실행 및 배포 확인

```sh
python -m pip install -r requirements.txt
streamlit run app.py
```

- v3.0의 실제 서비스 갱신에는 [배포 설정](v3.0_배포_설정.md)에 따라 운영 PostgreSQL 및 별도 Python 격리 실행 서비스 연결이 갖춰져야 합니다. 로컬 검증 결과와 배포 현황은 [v3.0 버전 설명](버전_설명_v3.0_2026-12-21.md)에 기록합니다.

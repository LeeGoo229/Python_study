# Sever 실행 파일 안내 (2026-12-21 / v2.0 / 2.0.0 기준)

| 경로 | 용도 |
| --- | --- |
| `app.py` | Streamlit 앱 시작점 (`2.0.0`, 2026-12-21 기준) |
| `requirements.txt` | `scikit-learn>=1.3.0`, `mlxtend>=0.23.0`, `xgboost>=2.0.0`, `lightgbm>=4.0.0`, `networkx>=3.0`, `statsmodels>=0.15.0,<0.16`을 포함한 실행 의존성 |
| `modules/notebook_loader.py` | 교재 카탈로그(82개 실습 단원 + Reference 1개 = 총 83항목), 버전별 매니페스트 필터링 및 노트북 로더 |
| `운영문서/release_manifest.json` | 릴리즈 버전(`v1.0`~`v2.0`)별 단원 필터링 및 버전 설명 문서 매핑 매니페스트 |
| `modules/python_runner.py` | 파이썬 실습 실행 |
| `modules/sql_runner.py` | SQL 실습 실행 (`SQL_CURRICULUM` 1~10번: 기초, CTE·윈도우 함수, 거래 분석 및 JOIN 검증, DuckDB/SQLite 호환) |
| `modules/diff_viewer.py` | 풀이·답안 비교 |
| `modules/quiz_manager.py` | 개념 퀴즈 v2 필터링(버전 `v1.0`~`v2.0`·난이도 `easy`/`medium`/`hard`), 5문제 랜덤 추출 및 유연한 채점 엔진 |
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

- GitHub `main` 브랜치에 v2.0 반영본을 푸시하면 Streamlit Community Cloud 앱 갱신이 시작됩니다. 2026-12-21 현재 로컬 통합 테스트를 완료했으며, 원격 푸시와 서비스 배포는 별도로 확인해야 합니다.

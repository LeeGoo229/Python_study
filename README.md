# 💻 Code Study — Python · SQL · 통계학 공부실 및 실습실 (v3.0)

> **Python 데이터 분석 & 시각화 & 기초 통계 & SQL 쿼리 실습을 한곳에서 제공하는 인터랙티브 웹 대시보드**
>
> 🌐 **GitHub Repository**: [https://github.com/LeeGoo229/Python_study](https://github.com/LeeGoo229/Python_study)

---

## 🌟 주요 특징

1. **원스톱 인터랙티브 학습 환경 (Zero-Setup)**:
   - Python, SQL, 통계학 각각의 공부실에서 이론·예제·치트시트를 열람하고, 실습실에서 문제 풀이와 모범 답안을 비교합니다. Python 코드 실행은 별도 격리 서비스 설정을 통해 제공합니다.
2. **주피터 노트북 246종 커리큘럼 연동**:
   - `Study_Python`의 핵심 개념과 연습문제(`_Practice.ipynb`), 그리고 `Study_Python_Answer`의 모범 답안(`_Answer.ipynb`)이 실시간 동기화됩니다.
   - v2.0 카탈로그에는 이론·실습 164개와 답안 82개, 총 246개 노트북(82개 실습 단원 + Reference 1개 = 83개 항목)이 등록되어 있습니다. 공식 참고 자료는 KANT `3_Learning/KANT`를 기준으로 합니다.
   - 공부실과 실습실의 선택 단원이 연동되며, 내부 릴리즈 매니페스트의 최신 커리큘럼을 표시합니다.
3. **SQL 공부실 및 실습실 (DuckDB/SQLite 및 PostgreSQL)**:
   - 내장 DuckDB·SQLite와 연결 설정된 PostgreSQL에서 실전 SQL 10문항을 연습합니다. 로그인한 학습자는 PostgreSQL 세션별 임시 실습 테이블을 초기화할 수 있습니다. PostgreSQL 쿼리 치트시트는 표·실행 예제·결과 해설을 MD·HTML·PDF로 제공합니다.
4. **라인별 코드 Diff 비교**:
   - 내가 작성한 코드와 모범 답안을 한눈에 비교해 다른 점과 개선점을 파악할 수 있습니다.
5. **학습 진도율 관리**:
   - 학습자가 ID·비밀번호로 가입하면 공부실·실습실별 완료 상태, 과목별 진도, 마지막 학습 위치와 퀴즈 이력이 PostgreSQL에 저장됩니다. 관리자 화면에서 학습자 진도율과 응시 이력, 계정 비활성화 및 비밀번호 초기화를 관리합니다. 게스트 진도는 접속 세션 내에서 유지됩니다.
6. **과목별 개념 퀴즈 및 통합 퀴즈**:
   - `[0] Python_Basics`~`[10] Streamlit_WebApp` 및 `SQL 기초`를 아우르는 **총 800문항**을 제공합니다. 기존 750문항과 v2.0 신규 단원별 5문항(50문항)을 포함합니다.
   - 공부실·실습실의 개념 퀴즈와 상단 통합 퀴즈에서 과목·카테고리·난이도(`전체`/`쉬움`/`중간`/`어려움`) 필터링과 **`[출제하기]` 5문제 랜덤 추출(`st.session_state` 고정 및 다시 출제하기)**, 힌트 토글, 유연한 채점, 해설, 점수·정답률·다시풀기를 지원합니다.

---

## 📚 커리큘럼 구성

```text
Code_Study/
├── app.py                      # 메인 Streamlit 웹 대시보드
├── requirements.txt            # 클라우드 배포용 의존성 목록
├── modules/
│   ├── notebook_loader.py      # .ipynb 파서 및 커리큘럼 카탈로그
│   ├── platform_ui.py          # 공부실/실습실, 통계학 메뉴 및 진도 관리
│   ├── python_execution.py     # 별도 격리 서비스의 Python 실행 커넥터
│   ├── python_runner.py        # 격리 worker 내부의 코드 실행 & 시각화/표 캡처
│   ├── account_store.py        # PostgreSQL 계정·학습 기록 저장
│   ├── account_ui.py           # 학습자 로그인 및 관리자 Panel
│   ├── db_config.py            # 서버 측 접속 설정
│   ├── sql_runner.py           # DuckDB/SQLite 인메모리 쿼리 엔진
│   ├── postgres_runner.py      # PostgreSQL 임시 스키마 실습 엔진
│   ├── sql_study.py            # SQL 공부실 학습 자료
│   ├── diff_viewer.py          # 사용자 코드 vs 정답 비교 (Diff Viewer)
│   ├── quiz_manager.py         # 개념 퀴즈 v2 필터링, 5문제 랜덤 추출 및 유연한 채점 엔진
│   └── quiz_bank/              # 개념 퀴즈 Bank (총 800문항)
│
├── tests/
│   └── test_quiz_and_app.py    # 퀴즈 채점 단위 테스트 및 Streamlit AppTest UI 통합 테스트
│
├── Study_Python/               # [학습자용/업로드용] 교재 및 실습 문제
│   ├── Reference_CheatSheet/   # Python 핵심 문법 가이드 (HTML / MD / PDF 등)
│   ├── [0] Python_Basics/      # 기본 문법, 제어 흐름, 함수, 자료 분류, 라이브러리
│   ├── [1] Numpy/              # 배열과 벡터화 연산
│   ├── [2] Pandas/             # 데이터 확인, 병합, 집계, 정렬, 종합 EDA
│   ├── [3] Visualization/      # 분포, 관계, 비교, 추세, 텍스트/지도 시각화
│   ├── [4] Statistics/         # 기술통계, 정규분포/CLT, 확률, 추론통계(t-test·ANOVA·카이제곱·회귀·A/B테스트) 및 데이터
│   ├── [5] EDA_Advanced/       # 이커머스, 헬스케어, HR, 다변량, 프로덕트 지표·퍼널·코호트
│   ├── [6] Preprocessing/      # 결측/이상치, 스케일링, 인코딩, 파이프라인
│   ├── [7] Machine_Learning/   # 분류, 회귀, 머신러닝, 앙상블, 학습 회원 이탈 예측
│   ├── [8] Model_Evaluation/   # 혼동 행렬, 분류 지표, 로지스틱 회귀, 평가 PDF 및 데이터
│   ├── [9] Time_Series/         # 시계열 기초, 정상성, ARIMA·SARIMA, 기온·금융 응용
│   └── [10] Streamlit_WebApp/   # 웹 UI·시각화·예측 모델 연결
│
├── Study_Python_Answer/        # [관리자용/정답] 모든 실습의 모범 정답지 (.ipynb)
├── Study_SQL/                  # SQL 교재 및 PostgreSQL 치트시트
├── runner_service/             # 별도 Docker 호스트의 격리 코드 실행 서비스
└── README.md                   # 프로젝트, 커리큘럼, Drive 동기화 및 백업 지침
```

---

## 🚀 배포 및 로컬 실행 방법

- [PostgreSQL 계정·실습 DB 및 Streamlit Secrets 설정](운영문서/v3.0_배포_설정.md)
- [별도 호스트의 Python 격리 실행 서비스](runner_service/README.md)
- [v3.0 버전 설명 및 검증 상태](운영문서/버전_설명_v3.0_2026-12-21.md)

로그인과 PostgreSQL 실습에는 관리자 DB 설정이 필요하며, Python 코드 실행에는 별도 Docker 실행 서비스의 HTTPS 연결 설정이 필요합니다.

### 1. Streamlit Community Cloud를 통한 무료 웹 호스팅 (추천)

1. [Streamlit Community Cloud](https://share.streamlit.io/)에 접속하여 GitHub 계정으로 로그인합니다.
2. **`New app`** 버튼을 클릭합니다.
3. 설정 입력:
   - **Repository**: `LeeGoo229/Python_study`
   - **Branch**: `main`
   - **Main file path**: `app.py`
   - **App URL**: 원하는 도메인 입력 (예: `code-study.streamlit.app`)
4. **`Deploy!`** 버튼을 클릭하면 1~2분 내에 고유 URL이 발급되며 누구나 접속할 수 있습니다.
5. 운영 DB와 격리 Python 실행 서비스 설정 및 실제 동작 검증 후 GitHub `main` 업데이트로 배포합니다.

### 2. 로컬(Local)에서 실행하기

```bash
# 1. 리포지토리 클론
git clone https://github.com/LeeGoo229/Python_study.git
cd Python_study

# 2. 가상환경 생성 및 패키지 설치
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. 대시보드 실행
streamlit run app.py
```

브라우저가 자동으로 열리며 `http://localhost:8501`에서 대시보드를 사용할 수 있습니다.

---

## ☁️ Google Drive 자료 및 배포 관리

학습 과정의 공식 원본은 Google Drive [3_Learning/KANT](https://drive.google.com/drive/folders/13GMalL_BzpK_4NZCDk-w3A3-0Y6BsYss)입니다. FILE_STRUCTURE.md, QUICK_INDEX.md, CODE_NAME_MAP.md와 데이터 카탈로그를 기준으로 교재를 작성합니다. 아래 `Study_code` 구조는 배포 산출물의 관리 규칙입니다.

| 구분 | Google Drive 폴더명 | 설명 | 포함 내용 |
| :--- | :--- | :--- | :--- |
| **[1] 업로드용** | `업로드용` | 학습자 공유 및 대외 배포용 | `Study_Python` (치트시트, 실습 문제, 데이터셋) |
| **[2] 관리용** | `관리용` | 날짜별 교재·문제·정답 및 실행 소스 | `YYYY-MM-DD/Study_Python`, `YYYY-MM-DD/Answer`, `Sever` |
| **[3] 백업용** | `백업용` | 교체 직전 버전 압축 보관 | `YYYY-MM-DD` 아래 단계별 `_Backup` 폴더와 해당 Answer를 함께 담은 ZIP |

### 동기화 및 백업 규칙

- 상세 규칙은 [Study_code 폴더 관리 지침](Study_code_폴더관리지침.md)을 따릅니다.
- 교체 전에 이전 버전의 단계 폴더에 `_Backup`을 붙이고 같은 버전의 Answer와 함께 압축하여 업데이트 날짜 폴더에 보관합니다.
- 업로드용은 최신 자료, 관리용 날짜 폴더는 그 버전의 설명·연습문제·Answer, `Sever`는 실행 소스를 보관합니다. 저장소의 실제 답안 경로는 `Study_Python_Answer`를 유지합니다.
- 파일명·개수·해시와 앱 참조 경로를 확인하고, GitHub 및 Streamlit 배포 상태는 별도로 기록합니다.

---

## 📈 추후 SQL 확장 가이드

- `modules/sql_runner.py`에 DuckDB 기반 인메모리 테이블(`customers`, `products`, `orders`)이 기본 구성되어 있습니다.
- 새로운 SQL 실습 문제를 추가하려면 `modules/sql_runner.py`의 `SQL_CURRICULUM` 리스트에 문제 제목, 설명, 템플릿 쿼리, 모범 정답을 추가하면 웹 화면에 자동으로 반영됩니다.
- v2.0은 KANT 12월 16일 SQL 통합 과제의 평균 초과 거래, JOIN 정합성 검증, 그룹별 상위 상품 개념을 내장 예제 DB로 확장했습니다. `Study_SQL/`에는 별도 학습용 SQL 파일을 보관합니다.

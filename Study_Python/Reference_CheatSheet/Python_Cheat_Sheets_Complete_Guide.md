# 🐍 Python & AI/Data Science 핵심 치트시트 완벽 가이드북

**Python 및 8대 핵심 데이터 사이언스·AI 라이브러리(NumPy, Pandas, Polars, Scikit-Learn, PyTorch, TensorFlow, Matplotlib, Seaborn)** 치트시트 카드 9종의 핵심 문법과 실행 예제, 동작 원리를 정리한 학습 문서입니다.

각 장의 표에서 함수의 문법과 인수(파라미터)를 확인한 뒤 예제를 위에서부터 실행하세요. 예제는 외부 데이터 다운로드 없이 실행할 수 있도록 작은 데이터를 직접 만듭니다. 파일은 실습용 빈 폴더에서 생성하거나 임시 폴더에 저장합니다. 출력의 소수점, 난수, 모델 성능은 환경에 따라 조금 달라질 수 있습니다.

---

## 📂 수록 치트시트 목록

1. **[Core Python](#sec-1)** (변수, 자료형, 컬렉션, 제어문, 함수, 클래스, 가상환경 등)
2. **[NumPy](#sec-2)** (배열 생성, 형태 변환, 브로드캐스팅, 통계 집계, 행렬 연산 등)
3. **[Pandas](#sec-3)** (데이터 입출력, 필터링, 그룹 집계, 병합, 결측치 처리, 불리언 마스킹 등)
4. **[Polars](#sec-4)** (Rust 기반 연산, 지연 실행 LazyFrame, 표현식 등)
5. **[Scikit-Learn](#sec-5)** (전처리, 모델 학습, 교차 검증, 하이퍼파라미터 튜닝, 전체 워크플로우)
6. **[PyTorch](#sec-6)** (텐서 연산, Autograd 자동 미분, 신경망 설계, 학습 및 추론 루프)
7. **[TensorFlow & Keras](#sec-7)** (tf.data 파이프라인, 모델 빌드, 조기 종료, TFLite 변환)
8. **[Matplotlib](#sec-8)** (플롯 유형, 서브플롯, 스타일링, 고해상도 저장 및 출력)
9. **[Seaborn](#sec-9)** (통계 차트, 범주형/분포형 플롯, 히트맵, 페어플롯, 테마 & 팔레트)
10. **[Matplotlib vs Seaborn 비교 가이드](#sec-10)** (라이브러리별 강점 및 실무 선택 가이드)

---

<span id="sec-1"></span>
## 1. 🐍 Core Python 치트시트 (기초 문법 및 핵심 개념)

Python은 동적 타입 언어입니다. 변수에 값을 연결하고, 함수 및 반복문은 보통 공백 4칸의 들여쓰기로 블록을 구분합니다.

### 핵심 문법 정리표

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| 변수·자료형 | `x = 10`, `type(x)` | `int`, `float`, `str`, `bool` | 값 저장 및 자료형 확인 |
| List | `list(iterable)`, `a.append(v)` | `iterable` 원소, `v` 추가 값 | 순서가 있고 수정 가능한 컬렉션 |
| Tuple | `tuple(iterable)`, `(1, 2)` | 원소, 변경 불가 | 고정된 좌표·다중 반환값 |
| Set | `set(iterable)`, `a & b`, `a.union(b)` | 두 집합, `a - b` 차집합 | 중복 제거·교집합·합집합 |
| Dictionary | `dict()`, `d.get(key, default)` | 키, 기본값 | 키로 값 검색, 평균 O(1) |
| 인덱싱·슬라이싱 | `a[i]`, `a[start:stop:step]` | `stop` 제외, 인덱스 0부터 | 일부 원소 선택 |
| If / Elif / Else | `if 조건: ...` | 참/거짓 조건 | 실행 경로 분기 |
| For / `range()` | `for i in range(1, 5, 2):` | 시작, 종료(제외), 간격 | 정해진 범위 반복 |
| While | `while 조건: ...` | 반복 종료 조건 | 조건이 참인 동안 반복 |
| 함수·Lambda | `def add(a, b=1): ...`, `lambda x: x**2` | 위치·키워드 인수, 기본값 | 재사용 가능한 동작·익명 함수 |
| List comprehension | `[x**2 for x in a if x > 0]` | 반복 대상과 조건 | 변환 및 필터링한 새 리스트 |
| `map()`, `filter()` | `map(fn, a)`, `filter(fn, a)` | 변환/조건 함수, 반복 대상 | 변환·추출(이터레이터 반환) |
| `zip()` | `zip(a, b)` | 여러 반복 대상, `strict=True` 길이 검사 | 같은 위치끼리 튜플로 결합 |
| `*args`, `**kwargs` | `def f(*args, **kwargs):` | 위치 인수 튜플, 키워드 딕셔너리 | 가변 개수의 인수 받기 |
| 예외 처리 | `try: ... except ValueError: ...` | 잡을 예외 유형 | 오류 상황의 대체 처리 |
| Class | `class Person: ...`, `__init__(self, name)` | 인스턴스 `self`, 초기값 | 속성과 메서드 묶기 |
| Module | `import math`, `from math import sqrt` | 모듈·이름 | 다른 코드 재사용 |
| File I/O | `with open(path, 'r', encoding='utf-8') as f:` | `r` 읽기, `w` 덮어쓰기, 인코딩 | 자동으로 파일 닫기 |
| Virtual Environment | `python -m venv .venv` | 생성할 디렉터리 | 프로젝트별 라이브러리 격리 |

### 실습 1. 자료구조와 반복

```python
x = 10
nums = [1, 2, 2, 3]
nums.append(4)
point = (2, 5)
print(type(x).__name__, nums[1:3], point)
print(sorted(set(nums)))
print({1, 2} & {2, 3}, sorted({1, 2}.union({2, 3})))
print({1, 2} - {2, 3})
scores = {'Kim': 80, 'Lee': 90}
print(scores.get('Park', 0))
for i in range(1, 5, 2):
    if i == 1:
        print('first')
    elif i == 3:
        print('third')
    else:
        print('other')
n = 2
while n > 0:
    print(n)
    n -= 1
```

결과 해설

- `int [2, 2] (2, 5)`가 출력됩니다. 슬라이스 종료 위치 3은 포함하지 않습니다. 리스트는 수정 가능하고 튜플은 원소 대입이 불가능합니다.
- 집합의 중복을 제거하면 `[1, 2, 3, 4]`입니다. 교집합은 `{2}`, 합집합은 `[1, 2, 3]`, 차집합은 `{1}`입니다. 집합 자체의 순서는 보장하지 않으므로 정렬이 필요하면 `sorted()`를 사용합니다.
- Park의 키가 없어 기본값 `0`을 얻습니다. `range`는 1과 3만 생성하고 `while`은 2, 1을 출력한 뒤 종료합니다.

### 실습 2. 함수와 컬렉션 변환

```python
def add(a, b=1):
    return a + b

def report(*args, **kwargs):
    return sum(args), kwargs.get('unit', 'points')

nums = [-2, 1, 3]
print(add(4), add(4, b=10))
print([n**2 for n in nums if n > 0])
print(list(map(int, ['1', '2', '3'])))
print(list(filter(lambda n: n > 0, nums)))
print(list(zip(['A', 'B'], [80, 90])))
print(report(80, 90, unit='score'))
```

결과 해설

- `5 14`에서 두 번째 호출은 기본값을 10으로 바꿉니다.
- `[1, 9]`는 양수의 제곱, `[1, 2, 3]`은 문자열 변환, `[1, 3]`은 양수 추출 결과입니다. `map`, `filter`, `zip`은 `list()`로 감싸 실제 원소를 확인합니다.
- `[('A', 80), ('B', 90)]`는 이름과 점수가 위치별로 연결된 값입니다. `zip` 기본 동작은 가장 짧은 입력에서 멈춥니다. `report`는 `(170, 'score')`를 반환합니다.

### 실습 3. 클래스, 모듈, 예외와 파일

```python
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

class Person:
    def __init__(self, name):
        self.name = name

    def greet(self):
        return f'Hello, {self.name}'

print(Person('Kim').greet(), sqrt(81))
try:
    print(int('abc'))
except ValueError:
    print('not a number')

with TemporaryDirectory() as directory:
    path = Path(directory) / 'note.txt'
    with open(path, 'w', encoding='utf-8') as f:
        f.write('Python')
    with open(path, 'r', encoding='utf-8') as f:
        print(f.read())
```

결과 해설

- `Hello, Kim 9.0`은 인스턴스의 이름과 표준 라이브러리 함수 결과입니다. 변환할 수 없는 문자열을 `int`로 읽으면 `ValueError`가 발생하여 `not a number`를 출력합니다.
- `Python`은 방금 저장한 파일 내용입니다. `with` 블록을 나가면 파일은 자동으로 닫히며 임시 폴더도 삭제됩니다.

### 실습 4. 가상환경 만들기

아래 명령은 터미널에서 실습용 빈 폴더를 열어 실행합니다.

```sh
python -m venv .venv
```

macOS/Linux에서는 `source .venv/bin/activate`, Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`로 활성화합니다. `python -m pip --version`의 경로가 `.venv` 안이면 성공입니다. 종료는 `deactivate`를 실행합니다.

공식 문서: [Python 튜토리얼](https://docs.python.org/3/tutorial/)

---

<span id="sec-2"></span>
## 2. 🔢 NumPy 치트시트 (고성능 다차원 수치 계산)

NumPy의 `ndarray`는 동일 자료형의 원소를 다차원 배열로 다룹니다. 설치는 `python -m pip install numpy`입니다.

### 핵심 코드 및 기능

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `array()` | `np.array([1, 2, 3], dtype=float)` | 데이터, `dtype` | 배열 생성 |
| `zeros()`, `ones()` | `np.zeros((2, 3))`, `np.ones((2, 3))` | `shape`, `dtype` | 0 또는 1로 초기화 |
| `arange()` | `np.arange(0, 10, 2)` | 시작, 종료(제외), 간격 | 일정 간격 값 생성 |
| `linspace()` | `np.linspace(0, 1, 5)` | `start`, `stop`, `num` | 지정 개수의 균등 값(기본 종료 포함) |
| 난수 | `np.random.rand(2, 3)`, `rng.random((2, 3))` | 각 차원, `default_rng(seed)` | 0 이상 1 미만 균일 난수 |
| `eye()` | `np.eye(3)` | 행 수, `M` 열 수, `k` 대각선 | 단위 행렬 |
| 배열 속성 | `a.shape`, `a.ndim`, `a.dtype` | 인수 없음 | 형상, 차원 수, 자료형 조회 |
| `reshape()` | `a.reshape(3, 2)` | 새 형상(원소 수 동일), `-1` 자동 계산 | 차원 재배치 |
| 선택·마스킹 | `a[0, 1]`, `a[:, 1:]`, `a[a > 3]` | 0 기반 인덱스, 슬라이스, 조건 | 값·행·열·조건 추출 |
| 브로드캐스팅 | `a + 5`, `a + [10, 20, 30]` | 끝 차원부터 크기 같거나 1 | 반복문 없이 연산 |
| 행렬곱 | `a @ b`, `np.matmul(a, b)` | 내부 차원 크기 일치 | 선형 대수 곱셈 |
| 집계 | `np.sum(a, axis=0)`, `np.mean(a)` | `axis=None` 전체, 0 열별, 1 행별 | 합계·평균 |
| `std()`, `min()`, `max()` | `np.std(a)`, `np.min(a)`, `np.max(a)` | `axis`, `ddof` 표준편차 보정 | 퍼짐·최솟값·최댓값 |
| `argmax()`, `argmin()` | `np.argmax(a, axis=1)` | 축, 생략하면 평탄화 | 최댓값·최솟값의 위치 |
| `concatenate()`, `vstack()` | `np.concatenate((a, b), axis=0)`, `np.vstack((a, b))` | 배열 묶음, 결합 축 | 배열 연결·수직 쌓기 |
| `split()` | `np.split(a, 3, axis=1)` | 분할 개수/인덱스, 축 | 균등 분할 |

### 실습 1. 배열 생성과 형태

```python
import numpy as np

a = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.int64)
print(a.shape, a.ndim, a.dtype)
print(a.reshape(3, 2))
print(np.zeros((2, 3)), np.ones((2, 3)))
print(np.arange(0, 10, 2))
print(np.linspace(0, 1, 5))
rng = np.random.default_rng(42)
print(rng.random((2, 3)).round(2))
print(np.eye(3))
```

결과 해설

- `(2, 3) 2 int64`는 2행 3열, 2차원 정수 배열을 뜻합니다. `reshape` 결과는 `[[1, 2], [3, 4], [5, 6]]`입니다. 원소 6개는 그대로입니다.
- `zeros`, `ones`는 각각 0과 1로 채운 2×3 배열입니다. `arange`는 `[0, 2, 4, 6, 8]`, `linspace`는 `[0, 0.25, 0.5, 0.75, 1]`입니다.
- 난수는 시드 42로 재현할 수 있으며, `eye`는 대각선만 1인 3×3 단위행렬을 반환합니다. 전역 난수 API `np.random.rand(2, 3)`도 사용할 수 있습니다.

### 실습 2. 선택, 연산, 통계와 결합

```python
import numpy as np

a = np.array([[1, 2, 3], [4, 5, 6]])
print(a[0, 1], a[:, 1:], a[a > 3])
print(a + 5, a + [10, 20, 30])
b = np.array([[1], [0], [2]])
print(a @ b)
print(a.sum(), a.mean(axis=0), a.mean(axis=1))
print(round(a.std(), 2), a.min(), a.max())
print(a.argmax(), a.argmax(axis=1), a.argmin())
print(np.concatenate((a, a), axis=1).shape)
print(np.vstack((a, a)).shape)
print([part.tolist() for part in np.split(a, 3, axis=1)])
```

결과 해설

- `a[0, 1]`은 2, 슬라이스는 두 번째 열부터, 마스킹은 `[4, 5, 6]`을 추출합니다.
- 스칼라 5는 모든 값에 더해지고 길이 3의 벡터는 각 행에 더해집니다. 행렬곱 결과는 `[[7], [16]]`이고 `a * a`는 원소별 곱셈입니다.
- 총합은 21, 열별 평균 `[2.5, 3.5, 4.5]`, 행별 평균 `[2, 5]`, 표준편차 약 1.71, 범위는 1~6입니다. `argmax()`는 평탄화한 인덱스 5, 각 행에서는 `[2, 2]`입니다. `argmin()`은 0입니다.
- 결합 결과는 `(2, 6)`과 `(4, 3)`이며, 열축 분할은 `[[[1], [4]], [[2], [5]], [[3], [6]]]`입니다. 균등 분할은 해당 축의 길이가 개수로 나누어떨어져야 합니다.

공식 문서: [NumPy 초보자 가이드](https://numpy.org/doc/stable/user/absolute_beginners.html)

---

<span id="sec-3"></span>
## 3. 🐼 Pandas 치트시트 (데이터 조작 및 분석)

DataFrame은 행과 이름이 있는 열로 구성된 표입니다. 한 열은 Series입니다. CSV, Excel, SQL 등 정형 데이터를 탐색하고 분석합니다. 설치는 `python -m pip install pandas`입니다.

### 주요 기능별 사용법

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `read_csv()`, `to_csv()` | `pd.read_csv(path)`, `df.to_csv(path)` | `sep`, `encoding`, `index=False` 저장 시 | CSV 읽기·쓰기 |
| `DataFrame()` | `pd.DataFrame({'score': [80, 90]})` | 열 이름과 동일 길이 데이터 | 표 직접 생성 |
| `head()`, `info()`, `describe()` | `df.head(2)`, `df.info()`, `df.describe()` | 행 개수, `include` 통계 대상 | 자료형·비결측·통계 확인 |
| 속성 | `df.shape`, `df.columns`, `df.dtypes` | 인수 없음 | 크기·열 이름·자료형 |
| 선택 | `df['score']`, `df[['name', 'score']]` | 열 하나 또는 열 목록 | Series 또는 DataFrame |
| 불리언 마스킹 | `df[(df['score'] > 80) & (df['team'] == 'A')]` | 조건을 각각 괄호로 감싸기, `&`, `\|` | 다중 조건 필터링 |
| `sort_values()` | `df.sort_values('score', ascending=False)` | `by`, `ascending` | 점수 순위 정렬 |
| `groupby()`, `agg()` | `df.groupby('team')['score'].agg(['sum', 'mean'])` | 그룹 키, 집계 함수 목록 | 팀별 합계·평균 |
| `pivot_table()` | `df.pivot_table(values='score', index='team', columns='name', aggfunc='sum')` | 값, 행·열 키, 함수, `fill_value` | 교차 집계 표 |
| `merge()` | `pd.merge(df, other, on='id', how='inner')` | 조인 키, `inner`, `left`, `outer` 등 | 키 기반 결합 |
| `concat()` | `pd.concat([df, other], axis=0, ignore_index=True)` | 객체 목록, `axis`, 인덱스 재생성 | 행·열 연결 |
| `drop()`, `rename()` | `df.drop(columns=['date'])`, `df.rename(columns={'score': 'points'})` | 열 목록/이름 매핑 | 열 삭제·변경 |
| `fillna()`, `dropna()` | `df.fillna({'score': 0})`, `df.dropna(subset=['score'])` | 대체값, 검사할 열 | 결측값 대체·제거 |
| `apply()` | `df['score'].apply(lambda x: x * 2)` | 함수 | 원소별 사용자 정의 변환 |
| `value_counts()`, `unique()` | `df['team'].value_counts()`, `df['team'].unique()` | 빈도 `normalize=True` 가능 | 값별 빈도·고유값 |
| `to_datetime()` | `pd.to_datetime(df['date'], format='%Y-%m-%d')` | 날짜 형식, `errors='coerce'` | 문자열 날짜 변환 |
| 문자열 접근자 | `df['name'].str.lower()`, `.str.upper()`, `.str.contains('A')` | 검색 패턴, `regex`, `na` | 열 단위 문자열 연산 |

### 실습 1. 입력, 탐색 및 필터링

```python
import pandas as pd
from pathlib import Path
from tempfile import TemporaryDirectory

df = pd.DataFrame({
    'id': [1, 2, 3, 4], 'team': ['A', 'A', 'B', 'B'],
    'name': ['Kim', 'Lee', 'Park', 'Choi'],
    'score': [80, 100, 70, None],
    'date': ['2026-01-01'] * 4,
})
with TemporaryDirectory() as directory:
    path = Path(directory) / 'scores.csv'
    df.to_csv(path, index=False)
    df = pd.read_csv(path)
print(df.head(2))
df.info()
print(df.describe())
print(df.shape, df.columns.tolist(), df.dtypes)
print(df['score'].tolist())
print(df[['name', 'score']])
print(df[df['score'] > 80]['name'].tolist())
mask = (df['score'] >= 80) & (df['team'] == 'A')
print(df[mask].sort_values('score', ascending=False))
```

결과 해설

- CSV를 다시 읽어도 4행 5열입니다. `head(2)`는 Kim, Lee를 보여주며 `info()`의 score 비결측 수는 3입니다. `describe()`의 score 평균은 약 83.33으로 결측값을 제외합니다.
- 단일 조건에서 `['Lee']`, 팀 A와 80점 이상 조건을 함께 만족하는 행은 Lee(100), Kim(80) 순입니다. Python의 `and` 대신 원소별 연산자 `&`를 사용합니다.

### 실습 2. 집계·조인·정제 (실습 1의 df 사용)

```python
print(df.groupby('team')['score'].agg(['sum', 'mean']))
print(df.pivot_table(values='score', index='team',
                     columns='name', aggfunc='sum', fill_value=0))
other = pd.DataFrame({'id': [1, 3], 'city': ['Seoul', 'Busan']})
print(pd.merge(df, other, on='id', how='inner')[['name', 'city']])
print(pd.concat([df, df], ignore_index=True).shape)
print(df.drop(columns=['date']).columns.tolist())
print(df.rename(columns={'score': 'points'}).columns.tolist())
clean = df.fillna({'score': 0})
print(clean['score'].tolist(), len(df.dropna(subset=['score'])))
print(clean['score'].apply(lambda x: x * 2).tolist())
print(df['team'].value_counts().to_dict(), df['team'].unique())
print(pd.to_datetime(df['date']).dt.year.tolist())
print(df['name'].str.lower().tolist())
print(df['name'].str.contains('K', regex=False).tolist())
```

결과 해설

- A팀 합계 180, 평균 90이고 B팀은 합계 및 평균 70입니다. 피벗은 팀을 행, 이름을 열로 만들며 없는 조합을 0으로 채웁니다.
- 내부 조인은 공통 키 1, 3만 남겨 Kim/Seoul, Park/Busan을 얻습니다. 같은 표 두 개를 행으로 이어 붙이면 `(8, 5)`입니다.
- `drop`과 `rename`은 새 DataFrame을 반환합니다. 결측을 0으로 대체하면 `[80, 100, 70, 0]`, 결측 행을 제거하면 3행입니다. 원래 df의 결측값은 남습니다.
- 두 배 점수는 `[160, 200, 140, 0]`이고 A/B 각각 2개입니다. 연도는 모두 2026, 이름은 소문자로 변환되며 K가 포함된 행은 Kim뿐입니다. `.str.upper()`는 반대로 대문자로 바꿉니다.

공식 문서: [10 minutes to pandas](https://pandas.pydata.org/docs/user_guide/10min.html)

---

<span id="sec-4"></span>
## 4. ⚡ Polars 치트시트 (차세대 초고속 데이터프레임)

Polars는 Rust 기반의 병렬 연산 엔진과 Arrow 호환 열 중심 구조를 사용합니다. `pl.col()`로 열에 적용할 표현식을 정의하고, LazyFrame은 실행 계획을 최적화한 후 실제 데이터를 계산합니다. 설치는 `python -m pip install polars`입니다.

### 핵심 개념 및 문법

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `DataFrame()` | `pl.DataFrame({'score': [90, 85]})` | 열 데이터, `schema` | 정형 데이터 생성 |
| CSV·Parquet | `pl.read_csv(path)`, `pl.read_parquet(path)` | 경로, CSV `separator` | 표 읽기 |
| 탐색 | `df.head(2)`, `df.shape`, `df.schema`, `df.describe()` | 행 개수, 속성 인수 없음 | 크기·형식·요약 통계 |
| `select()`, `col()` | `df.select('name', pl.col('score'))` | 열 이름, 표현식 | 열 또는 계산 결과 선택 |
| `filter()` | `df.filter(pl.col('score') > 80)` | 불리언 표현식 | 조건을 만족하는 행 |
| `sort()` | `df.sort('score', descending=True)` | 정렬 키, `descending` | 행 정렬 |
| `with_columns()`, `alias()` | `df.with_columns((pl.col('score') * 1.1).alias('boosted'))` | 표현식, 새 이름 | 기존 열 유지 및 파생 열 추가 |
| `group_by()`, `agg()` | `df.group_by('team').agg(pl.col('score').mean())` | 그룹 키, 집계 표현식 | 팀별 통계 |
| `join()` | `df.join(other, on='id', how='inner')` | 조인 키, `inner`, `left`, `full` 등 | 키로 표 결합 |
| `concat()` | `pl.concat([df, df], how='vertical')` | 표 목록, `how` | 행·열 방향 결합 |
| `fill_null()`, `drop_nulls()` | `df.fill_null(0)`, `df.drop_nulls(subset=['score'])` | 대체값, 검사 열 | null 대체·제거 |
| 지연 실행 | `df.lazy().filter(...).collect()` | 표현식, `collect()` 실행 | 최적화한 연산 계획 실행 |
| `scan_csv()` | `pl.scan_csv(path).select('score').collect()` | 파일 경로, 열 선택 | 파일 단계부터 지연 처리 |
| 저장 | `df.write_csv(path)`, `df.write_parquet(path)` | 경로, Parquet `compression` | CSV·압축 열 지향 파일 |
| `unique()`, `sample()` | `df.unique()`, `df.sample(n=2, seed=42)` | `subset`, 표본 수 `n`, 시드 | 중복 제거·표본 추출 |

### 실습 1. 표현식 중심 데이터 처리

```python
import polars as pl

df = pl.DataFrame({
    'id': [1, 2, 3, 4], 'team': ['A', 'A', 'B', 'B'],
    'name': ['Kim', 'Lee', 'Park', 'Choi'],
    'score': [80, 100, 70, None],
})
print(df.head(2), df.shape, df.schema)
print(df.select('name', 'score'))
print(df.filter(pl.col('score') > 80))
print(df.sort('score', descending=True, nulls_last=True))
print(df.with_columns((pl.col('score') * 1.1).alias('boosted')))
summary = df.group_by('team').agg(
    pl.col('score').mean().alias('avg_score')
).sort('team')
print(summary)
other = pl.DataFrame({'id': [1, 3], 'city': ['Seoul', 'Busan']})
print(df.join(other, on='id', how='inner').sort('id'))
print(pl.concat([df, df], how='vertical').shape)
print(df.fill_null(0), df.drop_nulls().shape)
```

결과 해설

- 원본은 4행 4열입니다. `select`는 이름과 점수 두 열만 가져옵니다. 80 초과인 Lee만 필터링되고, 내림차순 정렬에서는 Lee가 첫 행입니다.
- `boosted` 점수는 88, 110, 77, null입니다. 팀 평균은 A=90, B=70으로 null을 제외합니다. `sort('team')`으로 출력 순서를 고정합니다.
- 내부 조인은 id 1, 3만 남깁니다. 세로 결합은 `(8, 4)`, null을 제거하면 `(3, 4)`입니다. 부동소수점 `NaN`은 null과 다르며 `fill_nan` 등으로 별도 처리합니다.

### 실습 2. LazyFrame과 입출력 (실습 1의 df 사용)

```python
from pathlib import Path
from tempfile import TemporaryDirectory

plan = df.lazy().filter(pl.col('score') > 80).select('name', 'score')
print(plan.collect().rows())
print(pl.concat([df, df]).unique().height)
print(df.sample(n=2, seed=42).height)
print(df.describe())
with TemporaryDirectory() as directory:
    csv = Path(directory) / 'scores.csv'
    parquet = Path(directory) / 'scores.parquet'
    df.write_csv(csv)
    df.write_parquet(parquet)
    print(pl.read_csv(csv).shape, pl.read_parquet(parquet).shape)
    lazy = pl.scan_csv(csv).select('score').collect()
    print(lazy.shape)
```

결과 해설

- `plan`은 아직 결과 표를 계산하지 않은 계획입니다. `collect()`에서 `[('Lee', 100)]`을 얻습니다. 파일 전체가 필요하지 않으면 `scan_csv`로 시작해 읽을 열을 줄일 수 있습니다.
- 중복 제거 후 4행, 표본은 2행입니다. CSV와 Parquet 모두 다시 읽으면 `(4, 4)`, 필요한 score만 선택한 결과는 `(4, 1)`입니다.

공식 문서: [Polars Python API](https://docs.pola.rs/api/python/stable/reference/index.html)

---

<span id="sec-5"></span>
## 5. 🤖 Scikit-Learn 치트시트 (전통적 머신러닝 파이프라인)

### 머신러닝 모델 구축 표준 절차 (`Load Data → Split → Preprocess → Train → Evaluate → Save`)

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `load_iris()` | `load_iris(return_X_y=True)` | `return_X_y` | 예제 데이터와 정답 준비 |
| `train_test_split()` | `train_test_split(X, y, test_size=.2, stratify=y)` | 테스트 비율, 시드 `random_state`, 층화 | 훈련·테스트 분리 |
| `StandardScaler()` | `StandardScaler().fit_transform(X)` | `with_mean`, `with_std` | 수치형 표준화 |
| `OneHotEncoder()` | `OneHotEncoder(handle_unknown='ignore')` | 미지 범주 처리, `sparse_output` | 범주를 0/1 특성으로 변환 |
| `Pipeline()` | `Pipeline([('scale', scaler), ('model', model)])` | 이름과 처리 단계 쌍 | 전처리와 모델 묶기 |
| `RandomForestClassifier()` | `RandomForestClassifier(n_estimators=50)` | 트리 수, `max_depth`, 시드 | 여러 결정 트리로 분류 |
| `KNeighborsClassifier()` | `KNeighborsClassifier(n_neighbors=5)` | 이웃 수, 거리 기준 | 이웃 기반 분류 |
| `LinearRegression()`, `SVC()` | `LinearRegression()`, `SVC(C=1)` | `fit_intercept`, `C`, `kernel` | 선형 회귀, 서포트 벡터 분류 |
| `fit()`, `predict()` | `model.fit(X_train, y_train)`, `model.predict(X_test)` | 입력 특성 X, 정답 y | 학습·예측 |
| `cross_val_score()` | `cross_val_score(pipe, X, y, cv=5)` | `cv`, `scoring` | 여러 훈련/검증 분할 평가 |
| `GridSearchCV()` | `GridSearchCV(pipe, {'model__n_estimators': [50, 100]}, cv=5)` | 파라미터 후보, 폴드 수 | 교차 검증으로 설정 선택 |
| 분류 지표 | `accuracy_score(y, pred)`, `precision_score(y, pred, average='macro')` | 정답, 예측, 평균 방식 | 정확도·정밀도·재현율(`recall_score`)·F1(`f1_score`) |
| 회귀 지표 | `mean_absolute_error(y, pred)`, `mean_squared_error(y, pred)`, `r2_score(y, pred)` | 정답·예측 | MAE·MSE·R² |
| `joblib.dump()`, `load()` | `joblib.dump(model, path)`, `joblib.load(path)` | 모델, 저장 경로 | 학습 파이프라인 저장·복원 |

### 실습 1. 분류 모델 학습·평가·저장

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import joblib
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.pipeline import Pipeline

X, y = load_iris(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
pipe = Pipeline([
    ('scaler', StandardScaler()),
    ('model', RandomForestClassifier(random_state=42)),
])
scores = cross_val_score(pipe, X_train, y_train, cv=5)
grid = GridSearchCV(pipe, {'model__n_estimators': [50, 100]}, cv=5)
grid.fit(X_train, y_train)
pred = grid.predict(X_test)
print(X_train.shape, X_test.shape, scores.round(2))
print(grid.best_params_)
print('accuracy:', accuracy_score(y_test, pred))
for metric in (precision_score, recall_score, f1_score):
    print(metric.__name__, metric(y_test, pred, average='macro', zero_division=0))
with TemporaryDirectory() as directory:
    path = Path(directory) / 'model.pkl'
    joblib.dump(grid.best_estimator_, path)
    restored = joblib.load(path)
    print((restored.predict(X_test) == pred).all())
```

결과 해설

- Iris 150개 중 훈련은 `(120, 4)`, 테스트는 `(30, 4)`입니다. 층화로 각 클래스 비율을 유지합니다. 5개 검증 점수와 선택된 트리 수(50 또는 100)가 출력됩니다.
- 정확도는 전체 정답 비율이며, 정밀도는 특정 클래스로 예측한 것 중 정답 비율, 재현율은 실제 해당 클래스 중 찾은 비율입니다. F1은 정밀도·재현율의 조화평균이며 `macro`는 클래스별 지표를 동일한 비중으로 평균 냅니다.
- 마지막 `True`는 저장한 모델의 예측이 동일하다는 뜻입니다. 테스트 데이터는 최종 평가에 사용하며, 전처리까지 Pipeline 안에서 학습하면 검증 데이터의 정보가 훈련으로 새어 들어가는 것을 방지합니다. 랜덤 포레스트는 일반적으로 표준화가 필수는 아니며 여기서는 Pipeline 구조를 학습합니다. `joblib.load()`는 신뢰하는 파일에만 사용하세요.

### 실습 2. 인코딩, KNN·SVC 및 선형 회귀

```python
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
print(encoder.fit_transform([['A'], ['B'], ['A']]))
print(encoder.transform([['C']]))
X = [[0], [1], [2], [3]]
y = [0, 0, 1, 1]
for clf in (KNeighborsClassifier(n_neighbors=1), SVC(C=1)):
    model = make_pipeline(StandardScaler(), clf).fit(X, y)
    print(model.predict([[0], [3]]))
reg = LinearRegression().fit([[1], [2], [3]], [3, 5, 7])
pred = reg.predict([[4], [5]])
print(pred.round(2))
print(mean_absolute_error([9, 11], pred),
      mean_squared_error([9, 11], pred), r2_score([9, 11], pred))
```

결과 해설

- 인코딩 결과는 `[[1, 0], [0, 1], [1, 0]]`이며 미지 범주 C는 `[0, 0]`입니다. KNN과 SVC 모두 이 작은 학습 예제에서 `[0, 1]`을 예측합니다.
- 선형 회귀는 y=2x+1 관계를 학습하여 `[9, 11]`을 예측합니다. MAE·MSE는 약 0, R²는 1입니다. 예제는 함수 동작을 확인하는 데 사용하며 실제 성능 평가에는 독립된 충분한 테스트 데이터가 필요합니다.

### scikit-learn 설치와 커리큘럼 실습

설치 명령은 `python -m pip install "scikit-learn>=1.3.0"`입니다.

아래 예제는 Iris를 분할하고 훈련 데이터로만 표준화와 KNN을 학습합니다.

```python
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_iris(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))
model.fit(X_train, y_train)
print(model.score(X_test, y_test))
```

출력은 0~1 사이의 테스트 분류 정확도입니다. 1이면 모든 테스트 샘플을 맞췄다는 의미입니다.

- [6] Preprocessing에서는 와인 스케일링과 신용 데이터 결측 처리·인코딩을 실습합니다.
- [7] Machine Learning에서는 KNN, 트리 특성 중요도, 선형·신경망 회귀를 실습합니다.
- 분류는 정확도와 클래스별 지표를, 회귀는 MAE, MSE, R²를 확인하세요.

공식 문서: [scikit-learn 시작하기](https://scikit-learn.org/stable/getting_started.html)

---

<span id="sec-6"></span>
## 6. 🔥 PyTorch 치트시트 (동적 신경망 및 딥러닝)

텐서는 CPU나 GPU에서 수치 연산을 수행하는 다차원 데이터입니다. Autograd는 연산의 기울기를 계산하고, 옵티마이저는 이를 이용해 모델 파라미터를 업데이트합니다. 설치는 [PyTorch 설치 안내](https://pytorch.org/get-started/locally/)의 운영체제별 명령을 확인하세요.

### PyTorch 핵심 패턴

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| 장치 | `torch.device('cpu')`, `torch.cuda.is_available()` | `cpu`, `cuda`, `mps` 등 환경별 선택 | 계산 장치 확인·설정 |
| `tensor()`, `zeros()`, `ones()` | `torch.tensor([1., 2.])`, `torch.zeros((2, 3))` | 데이터, 모양, `dtype`, `device` | 텐서 생성 |
| `matmul()` | `torch.matmul(x, y)`, `x @ y` | 내부 차원 호환 텐서 | 행렬곱 |
| Autograd | `torch.tensor(2., requires_grad=True)`, `y.backward()` | 미분 추적 여부, 스칼라 손실 | 자동 미분(`x.grad`) |
| `nn.Sequential()` | `torch.nn.Sequential(layer1, layer2)` | 레이어들 | 순차 신경망 |
| `nn.Linear()`, `ReLU()` | `torch.nn.Linear(10, 32)`, `torch.nn.ReLU()` | 입력·출력 특성 수, `bias` | 선형 변환·비선형 활성화 |
| 손실함수 | `torch.nn.MSELoss()`, `torch.nn.CrossEntropyLoss()` | `reduction`, 클래스 가중치 | 회귀 오차, 분류 오차(로짓 입력) |
| `optim.Adam()` | `torch.optim.Adam(model.parameters(), lr=.001)` | 학습 대상, 학습률 `lr` | 가중치 업데이트 |
| 학습 루프 | `zero_grad()`, `loss.backward()`, `step()` | 옵티마이저, 손실 | 기울기 초기화→역전파→업데이트 |
| 저장·로드 | `torch.save(model.state_dict(), path)`, `torch.load(path, weights_only=True)` | 경로, `map_location`, `weights_only`(최신 버전 기본 `True`) | 신뢰하는 모델 상태 저장·복원 |
| 추론 | `model.eval()`, `with torch.no_grad():` | 평가 모드, 미분 기록 중단 | 예측 계산 |

### 실습 1. 텐서와 자동 미분

```python
import torch

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
a = torch.tensor([[1., 2.], [3., 4.]], device=device)
b = torch.ones((2, 1), device=device)
print(torch.zeros((2, 3)))
print(torch.matmul(a, b))
x = torch.tensor(2.0, requires_grad=True)
y = x**2
y.backward()
print(x.grad.item())
```

결과 해설

- 영 텐서의 모양은 2×3입니다. 행렬곱 결과는 `[[3], [7]]`입니다. 같은 장치에 있는 텐서끼리 연산합니다.
- y=x²를 x로 미분하면 2x입니다. x=2일 때 `4.0`이 출력됩니다. `backward`는 기울기를 누적하므로 새 학습 단계에서는 초기화가 필요합니다.

### 실습 2. 회귀 신경망 학습·저장·추론

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import torch

torch.manual_seed(42)
X = torch.tensor([[0.], [1.], [2.], [3.]])
y = 2 * X + 1
model = torch.nn.Sequential(
    torch.nn.Linear(1, 32), torch.nn.ReLU(), torch.nn.Linear(32, 1)
)
criterion = torch.nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
model.train()
for epoch in range(200):
    optimizer.zero_grad()
    pred = model(X)
    loss = criterion(pred, y)
    loss.backward()
    optimizer.step()
    if epoch in (0, 199):
        print(epoch, round(loss.item(), 4))
model.eval()
with torch.no_grad():
    pred = model(torch.tensor([[2.]]))
    print('prediction:', pred.item())
with TemporaryDirectory() as directory:
    path = Path(directory) / 'model.pth'
    torch.save(model.state_dict(), path)
    restored = torch.nn.Sequential(
        torch.nn.Linear(1, 32), torch.nn.ReLU(), torch.nn.Linear(32, 1)
    )
    restored.load_state_dict(torch.load(path, map_location='cpu', weights_only=True))
    restored.eval()
    with torch.no_grad():
        print(torch.allclose(pred, restored(torch.tensor([[2.]]))))

logits = torch.tensor([[2., 0.], [0., 2.]])
labels = torch.tensor([0, 1])
print(round(torch.nn.CrossEntropyLoss()(logits, labels).item(), 3))
```

결과 해설

- 입력 X의 모양은 `(4, 1)`이고 y는 `[1, 3, 5, 7]`인 열 벡터입니다. 200회 학습하면 처음보다 손실이 줄고 x=2의 예측은 5에 가까워집니다. 매 회 새 예측과 손실을 계산한 뒤 역전파하고 가중치를 업데이트합니다.
- `eval()`은 Dropout 등의 평가 동작을 설정하고 `no_grad()`는 미분 기록을 중지합니다. 가중치만 저장하고 동일한 구조에 복원하면 마지막 비교가 `True`입니다. 전체 모델 객체를 직렬화하는 방식도 있지만 가중치 저장을 권장합니다.
- 분류 예제의 정답은 클래스 인덱스이며, CrossEntropyLoss에 softmax를 미리 적용하지 않습니다. 손실은 약 `0.127`입니다.

공식 문서: [PyTorch Learn the Basics](https://pytorch.org/tutorials/beginner/basics/intro.html)

---

<span id="sec-7"></span>
## 7. 🔶 TensorFlow & Keras 치트시트 (엔터프라이즈 AI & 배포)

TensorFlow는 텐서 계산과 모델 배포 기능을 제공하며 Keras는 레이어와 학습 절차를 높은 수준의 API로 묶습니다. 설치 가능한 Python 버전과 플랫폼은 [TensorFlow 설치 안내](https://www.tensorflow.org/install/pip)를 확인하세요.

### TensorFlow / Keras 워크플로우

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| 장치 조회 | `tf.config.list_physical_devices('GPU')` | 장치 유형 | GPU 확인 |
| `constant()`, `reshape()` | `tf.constant([1, 2, 3])`, `tf.reshape(x, (3, 1))` | 데이터, `dtype`, 새 형상 | 텐서 생성·재배치 |
| `Dataset.from_tensor_slices()` | `tf.data.Dataset.from_tensor_slices((X, y))` | 입력과 정답 등 동일 길이 텐서 | 샘플 단위 Dataset |
| `batch()`, `prefetch()` | `ds.batch(32).prefetch(tf.data.AUTOTUNE)` | 배치 크기, 미리 읽을 배치 수 | 학습 데이터 공급 효율화 |
| `Sequential()`, `Dense()` | `tf.keras.Sequential([tf.keras.layers.Dense(64, activation='relu')])` | 레이어 목록, 유닛 수, 활성화 | 신경망 구축 |
| `compile()` | `model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])` | 옵티마이저, 손실, 지표 | 학습 설정 |
| `EarlyStopping()` | `tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True)` | 검증 지표, 대기 횟수, 최적 가중치 복원 | 조기 종료 |
| `TensorBoard()` | `tf.keras.callbacks.TensorBoard(log_dir=path)` | 로그 경로 (`tensorboard` 패키지 필요) | 학습 지표 시각화 |
| `fit()` | `model.fit(X, y, epochs=10, batch_size=32, validation_data=(Xv, yv))` | 반복·배치 크기, 검증 데이터, `callbacks` | 모델 학습 |
| `evaluate()`, `predict()` | `model.evaluate(Xtest, ytest)`, `model.predict(Xnew)` | 테스트 데이터·예측 입력 | 평가·확률 예측 |
| `argmax()` | `tf.argmax(preds, axis=1)` | 축 | 가장 확률이 높은 클래스 |
| Keras 저장·로드 | `model.save('model.keras')`, `tf.keras.models.load_model(path)` | 파일 경로 | 모델 다시 학습·사용 |
| SavedModel | `model.export(path)`, `tf.saved_model.save(model, path)` | 폴더 경로 | TensorFlow 추론 배포 |
| TFLite | `tf.lite.TFLiteConverter.from_saved_model(path).convert()` | SavedModel 경로, 변환 옵션 | 경량 추론 모델 생성 |

### 실습 1. 텐서와 배치 데이터

```python
import tensorflow as tf

print(tf.config.list_physical_devices('GPU'))
x = tf.constant([1, 2, 3])
print(tf.reshape(x, (3, 1)).numpy())
dataset = tf.data.Dataset.from_tensor_slices(x)
dataset = dataset.batch(2).prefetch(tf.data.AUTOTUNE)
for batch in dataset:
    print(batch.numpy())
```

결과 해설

- 사용 가능한 GPU가 없다면 `[]`가 표시되고 CPU로 실행할 수 있습니다. 형태 변경 결과는 `[[1], [2], [3]]`입니다.
- 배치는 `[1, 2]`, `[3]` 두 개입니다. 마지막 배치가 작아도 기본 설정에서는 유지합니다. `prefetch`는 다음 배치를 미리 준비합니다.

### 실습 2. 분류 학습과 배포

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import tensorflow as tf

tf.keras.utils.set_random_seed(42)
X = np.array([[0.], [1.], [2.], [3.], [4.], [5.]], dtype='float32')
y = np.array([0, 0, 0, 1, 1, 1])
X_val = np.array([[0.5], [4.5]], dtype='float32')
y_val = np.array([0, 1])
X_test = np.array([[1.5], [3.5]], dtype='float32')
y_test = np.array([0, 1])
model = tf.keras.Sequential([
    tf.keras.Input(shape=(1,)),
    tf.keras.layers.Dense(64, activation='relu'),
    tf.keras.layers.Dense(2, activation='softmax'),
])
model.compile(optimizer='adam',
              loss='sparse_categorical_crossentropy', metrics=['accuracy'])
early_stop = tf.keras.callbacks.EarlyStopping(
    monitor='val_loss', patience=3, restore_best_weights=True
)
with TemporaryDirectory() as directory:
    root = Path(directory)
    log = tf.keras.callbacks.TensorBoard(log_dir=str(root / 'logs'))
    history = model.fit(X, y, epochs=50, batch_size=2, verbose=0,
                        validation_data=(X_val, y_val), callbacks=[early_stop, log])
    print('loss:', round(history.history['loss'][-1], 3))
    print('test:', model.evaluate(X_test, y_test, verbose=0))
    preds = model.predict(X_test, verbose=0)
    print(preds.round(3), tf.argmax(preds, axis=1).numpy())
    model.save(root / 'model.keras')
    restored = tf.keras.models.load_model(root / 'model.keras')
    print(np.allclose(preds, restored.predict(X_test, verbose=0)))
    model.export(str(root / 'saved_model'))
    converter = tf.lite.TFLiteConverter.from_saved_model(str(root / 'saved_model'))
    tflite_model = converter.convert()
    (root / 'model.tflite').write_bytes(tflite_model)
    print('TFLite bytes:', len(tflite_model))
```

결과 해설

- 6개 훈련 샘플과 별도의 검증·테스트 각 2개를 사용합니다. 2개의 출력 유닛은 클래스 0, 1의 확률이며 각 행의 합은 약 1입니다. `argmax`는 각 행에서 가장 확률이 큰 클래스 번호를 반환합니다.
- `val_loss`가 3회 연속 개선되지 않으면 조기 종료하며 최적 가중치를 복원합니다. `evaluate`는 테스트 손실과 정확도를 반환합니다. TensorBoard 콜백은 학습 로그를 기록합니다. `TensorBoard` 콜백은 `python -m pip install tensorboard`가 필요합니다. 이 데이터는 API 학습용이므로 실제 모델의 일반화 성능을 보장하지 않습니다(검증 환경에서는 테스트 정확도 0.5, 확률 예시 `[[0.418 0.582], [0.211 0.789]]`가 나왔으며 시드·버전에 따라 달라집니다).
- 저장한 `.keras` 모델과 원본 예측을 비교하면 `True`입니다. SavedModel 폴더를 만들고 TFLite 변환이 성공하면 0보다 큰 바이트 수가 출력됩니다. 최근 Keras에서는 `.keras`를 모델 저장 형식으로, `export()`를 추론용 SavedModel 생성에 사용합니다. `.h5`는 기존 HDF5 형식이며, `tf.saved_model.save()` 및 `TFLiteConverter.from_keras_model(model)`도 모델 및 환경에 따라 사용할 수 있습니다.

공식 문서: [TensorFlow Keras 가이드](https://www.tensorflow.org/guide/keras), [모델 저장과 복원](https://www.tensorflow.org/tutorials/keras/save_and_load)

---

<span id="sec-8"></span>
## 8. 📊 Matplotlib 치트시트 (데이터 시각화)

Figure는 전체 그림이고 Axes는 그 안의 차트 영역입니다. `plot` 등은 `plt` 또는 특정 Axes에서 사용할 수 있습니다. 설치는 `python -m pip install matplotlib`입니다.

### 다양한 차트 생성 및 레이아웃 제어

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `plot()` | `ax.plot(x, y, marker='o')` | `color`, `linestyle`, `marker`, `linewidth`, `label` | 순서에 따른 변화 |
| `bar()` | `ax.bar(x, y, width=.6)` | 범주, 값, 너비 | 범주별 값 비교 |
| `hist()` | `ax.hist(data, bins=4)` | 구간 개수 또는 경계, `density` | 분포 빈도 |
| `scatter()` | `ax.scatter(x, y, s=40)` | `s` 크기, `c` 색상 | 두 수치의 관계 |
| `pie()` | `ax.pie(sizes, labels=labels, autopct='%1.1f%%')` | 값·범주·비율 표시 | 전체 구성비 |
| `boxplot()` | `ax.boxplot(data)` | `whis` 수염 범위 | 중앙값·사분위수·이상치 후보 |
| `fill_between()` | `ax.fill_between(x, y, alpha=.4)` | x, y1, y2(기본 0), 투명도 | 영역 강조 |
| `figure()`, `subplots()` | `plt.figure(figsize=(8, 6))`, `plt.subplots(2, 2)` | 행·열 개수, 인치 크기 | 단일 Figure·다중 Axes |
| 제목·축 | `ax.set_title('Trend')`, `ax.set_xlabel('Day')`, `ax.set_ylabel('Sales')` | 문자열, 글꼴 크기 | 그래프 의미 표시 (`plt.title`, `xlabel`, `ylabel`도 가능) |
| `legend()`, `grid()` | `ax.legend()`, `ax.grid(True, linestyle='--')` | `label`, `loc`, 투명도 | 범례·격자 보조선 |
| `savefig()`, `show()` | `fig.savefig('plot.png', dpi=300, bbox_inches='tight')`, `plt.show()` | 파일, 해상도, 여백 | 저장 및 출력 |

### 실습 1. 네 가지 기본 차트

```python
import matplotlib.pyplot as plt

x = [1, 2, 3, 4]
y = [10, 15, 12, 20]
fig, ax = plt.subplots(2, 2, figsize=(8, 6), layout='constrained')
ax[0, 0].plot(x, y, color='red', linestyle='--',
              marker='o', linewidth=2, label='Sales')
ax[0, 0].set(title='Trend', xlabel='Day', ylabel='Sales')
ax[0, 0].legend()
ax[0, 0].grid(True, linestyle='--', alpha=0.7)
ax[0, 1].bar(x, y, width=0.6)
ax[0, 1].set_title('By day')
ax[1, 0].hist(y, bins=[10, 13, 16, 21])
ax[1, 0].set_title('Distribution')
ax[1, 1].scatter(x, y, s=40, color='teal')
ax[1, 1].set_title('Relationship')
fig.savefig('matplotlib_basic.png', dpi=300, bbox_inches='tight')
plt.show()
```

결과 해설

- 2×2 격자의 네 차트가 생성됩니다. 선 그래프는 10→15→12→20의 변화, 막대는 4일 차가 가장 높은 값임을 보여줍니다.
- 히스토그램 각 구간의 빈도는 2, 1, 1입니다. 산점도에는 4개의 점이 표시됩니다. `fig.savefig`로 300 DPI의 PNG를 저장한 뒤 `show()`로 화면에 표시합니다.

### 실습 2. 구성비, 사분위수, 영역

```python
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 3, figsize=(10, 4), layout='constrained')
axes[0].pie([30, 70], labels=['A', 'B'], autopct='%1.1f%%')
axes[0].set_title('Share')
axes[1].boxplot([10, 12, 14, 16, 18])
axes[1].set_title('Quartiles')
x, y = [1, 2, 3, 4], [10, 15, 12, 20]
axes[2].fill_between(x, y, color='skyblue', alpha=0.4)
axes[2].set_title('Area')
plt.show()
```

결과 해설

- 원 그래프는 A=30%, B=70%로 표시됩니다. 상자 그림 중앙선은 14, 제1·3사분위수는 12와 16입니다. 영역 차트는 선과 y=0 사이를 채웁니다.
- `plt.figure(figsize=(8, 6))`로 그림을 별도로 만들거나 `plt.title()` 등으로 현재 Axes를 설정할 수 있습니다. 여러 차트가 있을 때는 위처럼 Axes를 명시하면 의도한 위치에 그릴 수 있습니다.

공식 문서: [Matplotlib Quick start](https://matplotlib.org/stable/users/explain/quick_start.html)

---

<span id="sec-9"></span>
## 9. 🌊 Seaborn 치트시트 (통계적 데이터 시각화)

Seaborn은 Matplotlib 위에서 동작하며 DataFrame 열 이름을 사용해 통계 시각화를 구성합니다. 설치는 `python -m pip install seaborn`입니다. 아래 예제는 Seaborn 0.13 계열 이상 문법을 사용합니다.

### 주요 기능 및 API 일람표

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| `set_theme()`, `color_palette()` | `sns.set_theme(style='whitegrid')`, `sns.color_palette('Set2')` | 테마, `font_scale`, `palette`, `as_cmap` | 통일된 그래프 스타일 |
| `scatterplot()` | `sns.scatterplot(data=df, x='x', y='y', hue='team')` | 열 이름, `hue`, `size`, `style` | 수치의 관계와 범주 구분 |
| `lineplot()` | `sns.lineplot(data=df, x='x', y='y', errorbar='ci')` | `estimator`, `errorbar`, `hue` | 추세·불확실성 |
| `relplot()` | `sns.relplot(data=df, x='x', y='y', col='team')` | `kind`, `col`, `row`, `hue` | 관계형 여러 차트 |
| `barplot()` | `sns.barplot(data=df, x='team', y='y')` | `estimator`, `errorbar` | 범주별 평균(기본값) |
| `countplot()` | `sns.countplot(data=df, x='team')` | 범주 열, `hue` | 범주별 관측 빈도 |
| `boxplot()` | `sns.boxplot(data=df, x='team', y='y')` | `hue`, `whis` | 중앙값·사분위수 비교 |
| `violinplot()` | `sns.violinplot(data=df, x='team', y='y', hue='group', split=True)` | `split`, `inner`, `cut` | KDE 기반 분포 모양 |
| `histplot()` | `sns.histplot(data=df, x='y', bins=4, kde=True)` | 구간 수, `kde`, `hue` | 도수 분포 및 밀도 |
| `kdeplot()` | `sns.kdeplot(data=df, x='y', fill=True)` | `bw_adjust`, `fill` | 부드러운 확률 밀도 추정 |
| `heatmap()` | `sns.heatmap(df.corr(numeric_only=True), annot=True)` | `cmap`, `fmt`, `vmin`, `vmax` | 상관계수 등 수치 행렬 |
| `pairplot()` | `sns.pairplot(df, hue='team', corner=True)` | `vars`, `hue`, `diag_kind` | 수치 변수 쌍과 분포 |
| `jointplot()` | `sns.jointplot(data=df, x='x', y='y', kind='reg')` | `kind`, `height` | 산점도와 축별 분포 |
| `regplot()` | `sns.regplot(data=df, x='x', y='y', order=1)` | 다항식 차수, `ci` | 회귀선과 신뢰구간 |
| `clustermap()` | `sns.clustermap(matrix, cmap='vlag', standard_scale=1)` | 행렬, 스케일링 축, 군집 거리 | 계층 군집·히트맵 |
| `FacetGrid()` | `sns.FacetGrid(df, col='team').map_dataframe(sns.scatterplot, x='x', y='y')` | `row`, `col`, `hue` | 범주별 사용자 정의 차트 |
| Matplotlib 연동 | `ax.set_title('Title')`, `fig.savefig(path, dpi=300)` | 제목, `dpi`, `bbox_inches` | 축 및 저장 제어 |

### Seaborn 실전 예제 코드

#### 실습 1. 관계·범주·분포

```python
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

df = pd.DataFrame({
    'team': ['A'] * 4 + ['B'] * 4,
    'group': ['X', 'Y', 'X', 'Y'] * 2,
    'x': [1, 2, 3, 4] * 2,
    'y': [10, 12, 14, 16, 12, 16, 20, 24],
})
sns.set_theme(style='whitegrid', font_scale=1.0, palette='Set2')
fig, axes = plt.subplots(2, 4, figsize=(14, 7), layout='constrained')
sns.scatterplot(data=df, x='x', y='y', hue='team', ax=axes[0, 0])
sns.lineplot(data=df, x='x', y='y', errorbar=None, ax=axes[0, 1])
sns.barplot(data=df, x='team', y='y', errorbar=None, ax=axes[0, 2])
sns.countplot(data=df, x='team', ax=axes[0, 3])
sns.boxplot(data=df, x='team', y='y', ax=axes[1, 0])
sns.violinplot(data=df, x='team', y='y', hue='group',
               split=True, cut=0, ax=axes[1, 1])
sns.histplot(data=df, x='y', kde=True, bins=4, ax=axes[1, 2])
sns.kdeplot(data=df, x='y', fill=True, ax=axes[1, 3])
fig.savefig('seaborn_basic.png', dpi=300, bbox_inches='tight')
plt.show()
```

결과 해설

- 산점도에서 팀별 색상이 구분됩니다. 선 그래프의 x별 평균은 11, 14, 17, 20이고 막대 그래프의 팀 평균은 A=13, B=18입니다. `errorbar='ci'`를 적용하면 추정 평균의 신뢰구간도 표시할 수 있습니다. 작은 예제에서는 평균값을 보기 위해 생략했습니다.
- 빈도 막대는 각 팀 4개, 상자 그림 중앙값은 13과 18입니다. 바이올린은 그룹 X/Y 밀도 모양을 양쪽에 표시하며 `cut=0`으로 관측 범위 밖 연장을 막습니다.
- 히스토그램은 구간별 빈도를, KDE는 추정 밀도를 나타냅니다. KDE 곡선의 높이는 빈도수와 단위가 다르며 표본이 적으면 불안정할 수 있습니다.

#### 실습 2. 상관관계와 다변량 차트 (실습 1의 df 사용)

```python
fig, ax = plt.subplots(figsize=(5, 4), layout='constrained')
matrix = df[['x', 'y']].corr()
sns.heatmap(matrix, annot=True, cmap='coolwarm', fmt='.2f',
            vmin=-1, vmax=1, linewidths=0.5, ax=ax)
ax.set_title('Correlation Matrix')

g = sns.pairplot(df, vars=['x', 'y'], hue='team',
                 corner=True, diag_kind='hist', palette='Set2')
g.savefig('seaborn_pair.png', dpi=300, bbox_inches='tight')
sns.jointplot(data=df, x='x', y='y', kind='reg')
fig, ax = plt.subplots()
sns.regplot(data=df, x='x', y='y', order=1, ci=None, ax=ax)
sns.clustermap(df[['x', 'y']], cmap='vlag', standard_scale=1)
sns.relplot(data=df, x='x', y='y', col='team', kind='scatter')
grid = sns.FacetGrid(df, col='team')
grid.map_dataframe(sns.scatterplot, x='x', y='y', hue='group')
grid.add_legend()
print(sns.color_palette('mako', n_colors=3))
plt.show()
```

결과 해설

- 히트맵 대각선은 1이고 x-y 상관계수는 약 0.77입니다. 양의 관계를 뜻하며 인과관계를 증명하지는 않습니다. 실제로 `corr(numeric_only=True)`는 수치 열만 대상으로 합니다.
- 페어플롯의 대각선은 변수별 분포, 나머지 칸은 두 변수의 관계입니다. 조인트 플롯은 축별 주변 분포와 회귀선을 함께 보여줍니다. 회귀선은 전체 경향을 추정하며 `order=2` 등으로 다항식 차수를 조절할 수 있습니다.
- 클러스터맵은 비슷한 행·열을 모아 덴드로그램을 만듭니다. `standard_scale=1`은 열별 최소·최대 범위를 0~1로 조정합니다. `relplot`과 `FacetGrid`는 A, B 팀을 별도의 패널로 구분합니다. 팔레트 함수는 3개의 RGB 색상 튜플을 출력합니다. `as_cmap=True`로 연속 컬러맵도 생성할 수 있습니다.

공식 문서: [Seaborn API reference](https://seaborn.pydata.org/api.html)

---

<span id="sec-10"></span>
## 💡 Matplotlib vs Seaborn 완벽 비교 및 활용 가이드

| 비교 항목 | Matplotlib 📊 | Seaborn 🌊 |
| --- | --- | --- |
| 추상화 수준 | Figure, Axes 및 개별 그래픽 요소 세밀 제어 | 통계적 시각화를 위한 고수준 인터페이스 |
| Pandas 데이터프레임 연동 | `ax.scatter(df['x'], df['y'])` | `sns.scatterplot(data=df, x='x', y='y', hue='team')` |
| 통계 연산 기능 | 평균·신뢰구간 등을 직접 계산해 표현 가능 | 평균·신뢰구간·KDE·회귀선 자동 계산 지원 |
| 디자인 & 컬러 팔레트 | 스타일, 배치, 색상을 자유롭게 제어 | 테마와 통계 그래프용 팔레트 제공 |
| 추천 활용 시점 | 커스텀 레이아웃·인포그래픽·대시보드 | 탐색적 데이터 분석(EDA)·통계 보고서 |

### 두 라이브러리를 결합하는 주요 문법

| 함수·개념 | 문법 | 주요 파라미터 | 용도 |
| --- | --- | --- | --- |
| 직접 막대 그래프 | `ax.bar(summary.index, summary.values)` | 범주, 값 | 미리 집계한 데이터 표현 |
| 통계 막대 그래프 | `sns.barplot(data=df, x='team', y='score', ax=ax)` | `estimator`, `errorbar`, Axes | 원본 데이터로 평균 자동 집계 |
| `set_ylim()`, `annotate()` | `ax.set_ylim(0, 110)`, `ax.annotate('Peak', (1, 90))` | 축 하한·상한, 글자·좌표 | 축 제어 및 강조 |
| `savefig()` | `fig.savefig('comparison.png', dpi=300, bbox_inches='tight')` | 파일 경로, 해상도 | 동일 그림 전체 저장 |

### 실습. 같은 데이터로 평균을 비교하기

```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.DataFrame({'team': ['A', 'A', 'B', 'B'],
                   'score': [60, 80, 80, 100]})
summary = df.groupby('team')['score'].mean()
sns.set_theme(style='whitegrid')
fig, axes = plt.subplots(1, 2, figsize=(8, 4), layout='constrained')
axes[0].bar(summary.index, summary.values, color='steelblue')
axes[0].set_title('Matplotlib: precomputed')
sns.barplot(data=df, x='team', y='score', errorbar=None, ax=axes[1])
axes[1].set_title('Seaborn: automatic mean')
for ax in axes:
    ax.set_ylim(0, 110)
    ax.set_ylabel('Mean score')
axes[1].annotate('Peak: 90', xy=(1, 90), xytext=(0.5, 100),
                 arrowprops={'arrowstyle': '->'})
fig.savefig('comparison.png', dpi=300, bbox_inches='tight')
plt.show()
```

결과 해설

- 두 그래프 모두 A=70, B=90이라는 동일한 평균을 보여줍니다. 왼쪽은 Pandas로 먼저 계산하고, 오른쪽은 Seaborn이 원본 데이터에서 평균을 계산합니다.
- 오른쪽 차트에도 Matplotlib의 축 범위 설정과 주석 함수를 적용할 수 있습니다. 신뢰구간을 표시하려면 `errorbar='ci'`를 사용하고, 합계를 비교할 때는 `estimator='sum'`으로 지정합니다.

> **실무 권장 시너지 전략**  
> Seaborn으로 통계 차트를 빠르게 만든 후 Matplotlib의 `set_title()`, `set_ylim()`, `annotate()`, `savefig()`로 제목, 축 범위, 주석 및 저장을 제어합니다.

공식 문서: [Matplotlib](https://matplotlib.org/stable/users/explain/quick_start.html), [Seaborn](https://seaborn.pydata.org/api.html)

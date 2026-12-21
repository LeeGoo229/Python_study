# PostgreSQL 치트시트

> Code Study v3 · SQL 공부실 참고 자료. 모든 예제는 PostgreSQL 17에서 실제 실행해 결과를 확인했고, 예제마다 독립된 `TEMP` 표를 만듭니다.

## 이 문서 사용법

- 각 절은 **문법 표 → 실행 가능한 예제 → 결과 → 해설** 순서입니다. 예제의 SQL은 그대로 복사해 한 번에 실행할 수 있습니다.
- 예제 아래 `호환` 줄은 같은 SQL을 다른 엔진에서 돌린 결과입니다. ✅ 같은 결과 · ⚠️ 실행되지만 결과·형식이 다름 · ❌ 문법 오류. SQL 공부실의 내장 실행기는 DuckDB(없으면 SQLite)입니다.
- `ON CONFLICT`, `ILIKE`, `JSONB`, `ARRAY`, `string_agg`, `date_trunc`, `EXPLAIN` 출력은 PostgreSQL 기준입니다.

### 실행 범위(pg_temp)

| 구분 | 이 문서의 예제 | 사용하지 않는 것 |
| --- | --- | --- |
| 객체 | `CREATE TEMP TABLE`/`TEMP VIEW`/`CREATE INDEX`(임시 표 위) → `pg_temp_N` 스키마, 연결이 닫히면 삭제 | `public`·사용자 스키마 객체 |
| 데이터 | 임시 표의 `INSERT/UPDATE/DELETE` | 기존 운영 표 변경 |
| 함수 | 내장 함수·`generate_series`·`unnest` | `COPY ... FROM 파일`, `CREATE EXTENSION`, `ALTER SYSTEM`, 롤·DB 생성 |
| 트랜잭션 | `BEGIN/SAVEPOINT/COMMIT` (임시 표 대상) | 다른 세션과의 잠금 실험 |

> 직접 실습할 때도 먼저 `CREATE TEMP TABLE`로 연습 표를 만드세요. 실수해도 연결을 닫으면 모두 사라집니다.

## 한눈에 보기

| 하고 싶은 일 | 핵심 문법 | 절 |
| --- | --- | --- |
| 조건에 맞는 행 고르기 | `SELECT … WHERE … ORDER BY … LIMIT` | 1 |
| 그룹별 집계 | `GROUP BY … HAVING` | 2 |
| 표 연결 | `JOIN … ON`, `LEFT JOIN` | 3 |
| 표·데이터 변경 | `CREATE/ALTER`, `INSERT/UPDATE/DELETE`, `RETURNING`, `ON CONFLICT` | 4 |
| 단계 나누기·순위 | `WITH`, 서브쿼리, `OVER (…)` | 5 |
| 날짜·문자열 | `date_trunc`, `EXTRACT`, `split_part` | 6 |
| 성능 확인 | `CREATE INDEX`, `EXPLAIN` | 7 |
| 원자적 변경 | `BEGIN … COMMIT`, `SAVEPOINT` | 8 |
| 반정형 데이터 | `jsonb ->>`, `@>`, `ARRAY`, `unnest` | 9 |

## 1. SELECT · WHERE

처리 순서는 `FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT`입니다. NULL 비교는 `= NULL`이 아니라 `IS NULL`을 씁니다.

| 문법 | 용도 |
| --- | --- |
| `SELECT a, b AS x FROM t` | 열 선택·별칭 |
| `WHERE a IN (1,2)` | 후보 값 중 하나 |
| `WHERE a BETWEEN 1 AND 5` | 양 끝 포함 범위 |
| `WHERE s LIKE 'K%'` | 패턴(대소문자 구분) |
| `WHERE s ILIKE 'k%'` | 패턴(대소문자 무시, PostgreSQL 전용) |
| `ORDER BY a DESC LIMIT n OFFSET m` | 정렬·행 수 제한 |
| `SELECT DISTINCT a` | 중복 제거 |

### 예제 1. 기본 조회와 정렬

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name, salary FROM emp
WHERE dept = 'Dev' AND salary >= 500
ORDER BY salary DESC;
```

결과:

| name | salary |
| --- | --- |
| Lee | 650 |
| Kim | 500 |

**해설** · `WHERE`가 먼저 행을 거르고 `ORDER BY`가 결과를 정렬합니다. 두 조건은 `AND`이므로 모두 참인 Lee, Kim만 남습니다.

### 예제 2. IN · BETWEEN · LIMIT

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name, hired FROM emp
WHERE dept IN ('Dev','HR') AND hired BETWEEN '2022-01-01' AND '2024-12-31'
ORDER BY hired
LIMIT 2;
```

결과:

| name | hired |
| --- | --- |
| Kim | 2022-03-01 |
| Jung | 2024-02-20 |

**해설** · `BETWEEN`은 양 끝을 포함합니다. 2021년 입사한 Lee는 범위 밖이라 빠지고, `LIMIT 2`가 결과를 두 행으로 자릅니다.

### 예제 3. ILIKE (PostgreSQL 전용)

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name FROM emp WHERE name ILIKE 'k%' ORDER BY name;
```

결과:

| name |
| --- |
| Kim |

**해설** · `ILIKE`는 대소문자를 무시합니다. 소문자 `k%`로도 Kim이 조회됩니다. DuckDB는 지원하지만 SQLite에는 없어 `LOWER(name) LIKE 'k%'`로 대체합니다.

### 예제 4. NULL과 CASE

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE n(x int);
INSERT INTO n VALUES (1),(NULL),(3);
SELECT COUNT(*) AS rows_all, COUNT(x) AS non_null,
       SUM(CASE WHEN x IS NULL THEN 1 ELSE 0 END) AS nulls,
       COALESCE(SUM(x), 0) AS total
FROM n;
```

결과:

| rows_all | non_null | nulls | total |
| --- | --- | --- | --- |
| 3 | 2 | 1 | 4 |

**해설** · `COUNT(*)`는 모든 행, `COUNT(x)`는 NULL이 아닌 값만 셉니다. `COALESCE`는 NULL 대신 기본값을 돌려줍니다.

## 2. GROUP BY · HAVING · 집합 연산

`WHERE`는 그룹 전 행을, `HAVING`은 집계 후 그룹을 거릅니다. SELECT에 쓰는 비집계 열은 모두 `GROUP BY`에 있어야 합니다.

| 문법 | 용도 |
| --- | --- |
| `COUNT(*), SUM(x), AVG(x)` | 행 수·합계·평균 |
| `GROUP BY a` | 그룹당 한 행 |
| `HAVING COUNT(*) >= 2` | 집계 결과 조건 |
| `string_agg(s, ', ')` | 문자열 합치기(SQLite는 group_concat) |
| `agg FILTER (WHERE cond)` | 조건부 집계 |
| `UNION / INTERSECT / EXCEPT` | 합집합·교집합·차집합 |

### 예제 5. 그룹 집계와 HAVING

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT dept, COUNT(*) AS n, AVG(salary) AS avg_salary
FROM emp
GROUP BY dept
HAVING COUNT(*) >= 2
ORDER BY dept;
```

결과:

| dept | n | avg_salary |
| --- | --- | --- |
| Dev | 2 | 575 |
| Ops | 2 | 400 |

**해설** · HR은 1명뿐이라 `HAVING`에서 제외됩니다. 평균은 소수가 나올 수 있어 `AVG`는 `numeric`을 반환합니다.

### 예제 6. string_agg · FILTER

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT dept,
       string_agg(name, ', ' ORDER BY name) AS members,
       COUNT(*) FILTER (WHERE salary >= 500) AS high_paid
FROM emp GROUP BY dept ORDER BY dept;
```

결과:

| dept | members | high_paid |
| --- | --- | --- |
| Dev | Kim, Lee | 2 |
| HR | Jung | 0 |
| Ops | Choi, Park | 0 |

**해설** · `string_agg`는 그룹의 값을 한 문자열로 합칩니다. `FILTER`는 해당 집계에만 조건을 걸어 CASE보다 읽기 쉽습니다.

### 예제 7. UNION vs UNION ALL

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
SELECT COUNT(*) AS union_rows,
       (SELECT COUNT(*) FROM (SELECT 'James' AS n UNION ALL SELECT 'Mia' UNION ALL SELECT 'James') t) AS union_all_rows
FROM (SELECT 'James' AS n UNION SELECT 'Mia' UNION SELECT 'James') u;
```

결과:

| union_rows | union_all_rows |
| --- | --- |
| 2 | 3 |

**해설** · `UNION`은 중복 행을 제거해 2행, `UNION ALL`은 그대로 유지해 3행입니다. JOIN이 열을 옆으로 붙인다면 UNION은 결과를 위아래로 이어 붙이며 열 수와 타입이 대응해야 합니다.

### 예제 8. 집합 연산(EXCEPT)

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
SELECT x FROM (VALUES (1),(2),(3)) a(x)
EXCEPT
SELECT x FROM (VALUES (2)) b(x)
ORDER BY x;
```

결과:

| x |
| --- |
| 1 |
| 3 |

**해설** · `EXCEPT`는 앞 결과에서 뒤 결과와 같은 행을 뺍니다. 열 수와 타입이 서로 맞아야 하며 `UNION`은 중복을 제거하고 `UNION ALL`은 유지합니다.

## 3. JOIN

`INNER JOIN`은 양쪽에 모두 일치하는 행, `LEFT JOIN`은 왼쪽 행을 모두 유지하고 일치하지 않으면 오른쪽 열이 NULL입니다. 연결 키가 중복이면 행이 늘어납니다.

| 문법 | 용도 |
| --- | --- |
| `a JOIN b ON a.k = b.k` | 일치하는 행만 |
| `a LEFT JOIN b ON ...` | 왼쪽 전체 유지 |
| `a FULL JOIN b ON ...` | 양쪽 전체 유지 |
| `a CROSS JOIN b` | 모든 조합 |
| `... WHERE b.k IS NULL` | LEFT JOIN 후 짝 없는 행 찾기 |

### 예제 9. INNER vs LEFT JOIN

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
CREATE TEMP TABLE dept(dept text, city text);
INSERT INTO dept VALUES ('Dev','Seoul'),('Ops','Busan'),('Fin','Daegu');
SELECT e.name, e.dept, d.city
FROM emp e LEFT JOIN dept d ON d.dept = e.dept
ORDER BY e.id;
```

결과:

| name | dept | city |
| --- | --- | --- |
| Kim | Dev | Seoul |
| Lee | Dev | Seoul |
| Park | Ops | Busan |
| Choi | Ops | Busan |
| Jung | HR | NULL |

**해설** · HR 부서는 `dept` 테이블에 없어 `city`가 NULL로 남습니다. `JOIN`으로 바꾸면 Jung 행이 사라집니다.

### 예제 10. 짝 없는 행 찾기(anti join)

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
CREATE TEMP TABLE dept(dept text, city text);
INSERT INTO dept VALUES ('Dev','Seoul'),('Ops','Busan'),('Fin','Daegu');
SELECT d.dept
FROM dept d LEFT JOIN emp e ON e.dept = d.dept
WHERE e.id IS NULL;
```

결과:

| dept |
| --- |
| Fin |

**해설** · `LEFT JOIN` 뒤 오른쪽 키가 NULL인 행이 짝 없는 행입니다. 직원이 없는 Fin 부서가 나옵니다.

## 4. DDL · DML

DDL은 구조(`CREATE/ALTER/DROP`), DML은 데이터(`INSERT/UPDATE/DELETE`)를 바꿉니다. `UPDATE`·`DELETE`는 `WHERE`를 먼저 확인합니다. 이 문서의 예제는 모두 `TEMP` 객체만 만듭니다.

| 문법 | 용도 |
| --- | --- |
| `CREATE TEMP TABLE t(...)` | 세션 종료 시 사라지는 표 |
| `ALTER TABLE t ADD COLUMN c int` | 열 추가 |
| `INSERT INTO t VALUES (...)` | 행 추가 |
| `UPDATE t SET a=1 WHERE ...` | 행 수정 |
| `DELETE FROM t WHERE ...` | 행 삭제 |
| `DROP TABLE t / ALTER TABLE t DROP COLUMN c` | 표 전체·열 삭제 |
| `id int GENERATED ALWAYS AS IDENTITY` | 자동 증가 번호(SERIAL의 표준 방식) |
| `REFERENCES parent(col)` | 외래키(FOREIGN KEY) |
| `RETURNING *` | 변경된 행 즉시 반환 |
| `ON CONFLICT (k) DO UPDATE ...` | 중복 키면 갱신(upsert) |

### 예제 11. 표 정의와 제약

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE item(
  id    int PRIMARY KEY,
  name  text NOT NULL,
  price numeric(8,2) CHECK (price >= 0)
);
ALTER TABLE item ADD COLUMN stock int DEFAULT 0;
INSERT INTO item(id, name, price) VALUES (1,'pen',1200.50),(2,'note',3000);
SELECT * FROM item ORDER BY id;
```

결과:

| id | name | price | stock |
| --- | --- | --- | --- |
| 1 | pen | 1200.5 | 0 |
| 2 | note | 3000 | 0 |

**해설** · `PRIMARY KEY`·`NOT NULL`·`CHECK`가 잘못된 데이터를 막습니다. 나중에 추가한 `stock`은 `DEFAULT 0`으로 기존 행에도 채워집니다.

### 예제 12. IDENTITY · 외래키 · 열 삭제

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
CREATE TEMP TABLE port(code text PRIMARY KEY, port_name text);
CREATE TEMP TABLE pax(
  pax_id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  pax_name text NOT NULL,
  port text REFERENCES port(code),
  memo text
);
INSERT INTO port VALUES ('S','Southampton'),('C','Cherbourg');
INSERT INTO pax(pax_name, port) VALUES ('James','S'),('Mia','C');
ALTER TABLE pax DROP COLUMN memo;
SELECT p.pax_id, p.pax_name, o.port_name
FROM pax p JOIN port o ON o.code = p.port
ORDER BY p.pax_id;
```

결과:

| pax_id | pax_name | port_name |
| --- | --- | --- |
| 1 | James | Southampton |
| 2 | Mia | Cherbourg |

**해설** · `IDENTITY` 열은 값을 넣지 않아도 1, 2…가 자동 부여됩니다. `REFERENCES`는 `port`에 없는 코드를 넣지 못하게 막고, `ALTER TABLE … DROP COLUMN`은 열을 제거합니다. 표 전체를 지우는 `DROP TABLE`은 되돌릴 수 없으니 임시 표에서만 연습하세요.

### 예제 13. UPDATE · DELETE · RETURNING

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
UPDATE emp SET salary = salary + 50 WHERE dept = 'Ops';
DELETE FROM emp WHERE id = 5
RETURNING id, name;
```

결과:

| id | name |
| --- | --- |
| 5 | Jung |

**해설** · `RETURNING`은 삭제된 행을 바로 돌려줍니다. 마지막 문장의 결과만 표로 표시했습니다.

### 예제 14. ON CONFLICT 업서트

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE stock(sku text PRIMARY KEY, qty int);
INSERT INTO stock VALUES ('A',5);
INSERT INTO stock VALUES ('A',3),('B',7)
ON CONFLICT (sku) DO UPDATE SET qty = stock.qty + EXCLUDED.qty
RETURNING sku, qty;
```

결과:

| sku | qty |
| --- | --- |
| A | 8 |
| B | 7 |

**해설** · `sku='A'`는 이미 있어 충돌이 나므로 기존 수량 5에 새 값 3을 더해 8이 됩니다. `EXCLUDED`는 넣으려던 행을 가리킵니다. 새 키 `B`는 그대로 삽입됩니다.

## 5. 서브쿼리 · CTE · 윈도우 함수

서브쿼리는 값·목록·표 자리에 쓰는 SELECT입니다. CTE(`WITH`)는 단계에 이름을 붙입니다. 윈도우 함수는 행을 합치지 않고 그룹 안에서 순위·누적을 계산합니다.

| 문법 | 용도 |
| --- | --- |
| `WHERE x > (SELECT AVG(x) FROM t)` | 스칼라 서브쿼리 |
| `WHERE EXISTS (SELECT 1 ...)` | 존재 여부 |
| `WITH c AS (SELECT ...) SELECT ...` | CTE |
| `WITH RECURSIVE ...` | 재귀(계층·수열) |
| `ROW_NUMBER() OVER (PARTITION BY g ORDER BY x)` | 그룹별 번호 |
| `RANK() / DENSE_RANK()` | 동점 순위 |
| `SUM(x) OVER (ORDER BY d)` | 누적합 |
| `LAG(x) / LEAD(x) OVER (ORDER BY d)` | 이전·다음 행 값 |
| `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW` | 윈도우 범위(프레임) |
| `NTILE(n) OVER (ORDER BY x)` | n개 등급으로 분할 |
| `CREATE TEMP VIEW v AS SELECT ...` | 조회문을 이름으로 저장 |

### 예제 15. 평균 초과 행(서브쿼리)

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name, salary FROM emp
WHERE salary > (SELECT AVG(salary) FROM emp)
ORDER BY salary DESC;
```

결과:

| name | salary |
| --- | --- |
| Lee | 650 |
| Kim | 500 |

**해설** · 평균은 `(500+650+400+400+350)/5 = 460`입니다. 서브쿼리가 한 번 계산한 값을 바깥 `WHERE`가 비교합니다.

### 예제 16. CTE로 단계 나누기

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
WITH dept_avg AS (
  SELECT dept, AVG(salary) AS avg_sal FROM emp GROUP BY dept
)
SELECT e.name, e.salary, ROUND(d.avg_sal, 1) AS dept_avg
FROM emp e JOIN dept_avg d USING (dept)
WHERE e.salary > d.avg_sal;
```

결과:

| name | salary | dept_avg |
| --- | --- | --- |
| Lee | 650 | 575 |

**해설** · 먼저 부서 평균을 만든 뒤 JOIN해 자기 부서 평균보다 많이 받는 직원만 고릅니다. Ops의 두 직원은 평균과 같아 제외됩니다.

### 예제 17. 재귀 CTE

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
WITH RECURSIVE n(i) AS (
  SELECT 1
  UNION ALL
  SELECT i + 1 FROM n WHERE i < 5
)
SELECT SUM(i) AS total, COUNT(*) AS cnt FROM n;
```

결과:

| total | cnt |
| --- | --- |
| 15 | 5 |

**해설** · 시작 행 `1`에서 `i < 5`일 때까지 다음 행을 만듭니다. 종료 조건이 없으면 무한 반복되므로 반드시 둡니다.

### 예제 18. VIEW는 조회문을 저장

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
CREATE TEMP VIEW dev_emp AS
  SELECT id, name, salary FROM emp WHERE dept = 'Dev';
UPDATE emp SET salary = 700 WHERE id = 1;
SELECT * FROM dev_emp ORDER BY id;
```

결과:

| id | name | salary |
| --- | --- | --- |
| 1 | Kim | 700 |
| 2 | Lee | 650 |

**해설** · 뷰는 데이터를 복사하지 않고 조회문만 저장합니다. 원본 `emp`를 수정하면 뷰를 다시 조회할 때 새 값(700)이 보입니다.

### 예제 19. 프레임 · LEAD · NTILE · 비중

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name, salary,
       SUM(salary) OVER (ORDER BY id ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS two_row_sum,
       LEAD(salary) OVER (ORDER BY id) AS next_salary,
       NTILE(2) OVER (ORDER BY salary DESC, id) AS grade,
       ROUND(100.0 * salary / NULLIF(SUM(salary) OVER (), 0), 1) AS pct
FROM emp ORDER BY id;
```

결과:

| name | salary | two_row_sum | next_salary | grade | pct |
| --- | --- | --- | --- | --- | --- |
| Kim | 500 | 500 | 650 | 1 | 21.7 |
| Lee | 650 | 1150 | 400 | 1 | 28.3 |
| Park | 400 | 1050 | 400 | 1 | 17.4 |
| Choi | 400 | 800 | 350 | 2 | 17.4 |
| Jung | 350 | 750 | NULL | 2 | 15.2 |

**해설** · `ROWS BETWEEN 1 PRECEDING AND CURRENT ROW`는 현재 행과 바로 앞 행만 합칩니다. `NTILE(2)`는 급여 순으로 두 등급으로 나누고(홀수면 앞 등급이 한 행 많음), `NULLIF(…, 0)`는 분모가 0일 때 오류 대신 NULL을 만듭니다.

### 예제 20. 순위와 누적·이전 행

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ✅

```sql
CREATE TEMP TABLE emp(id int PRIMARY KEY, name text, dept text, salary int, hired date);
INSERT INTO emp VALUES
 (1,'Kim','Dev',500,'2022-03-01'),(2,'Lee','Dev',650,'2021-07-15'),
 (3,'Park','Ops',400,'2023-01-10'),(4,'Choi','Ops',400,'2020-11-30'),
 (5,'Jung','HR',350,'2024-02-20');
SELECT name, dept, salary,
       RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS rnk,
       SUM(salary) OVER (ORDER BY id) AS running,
       LAG(salary) OVER (ORDER BY id) AS prev_salary
FROM emp ORDER BY id;
```

결과:

| name | dept | salary | rnk | running | prev_salary |
| --- | --- | --- | --- | --- | --- |
| Kim | Dev | 500 | 2 | 500 | NULL |
| Lee | Dev | 650 | 1 | 1150 | 500 |
| Park | Ops | 400 | 1 | 1550 | 650 |
| Choi | Ops | 400 | 1 | 1950 | 400 |
| Jung | HR | 350 | 1 | 2300 | 400 |

**해설** · Ops의 Park·Choi는 급여가 같아 둘 다 `rnk=1`입니다. `running`은 id 순 누적합이고 첫 행의 `prev_salary`는 NULL입니다.

## 6. 날짜 · 문자열

날짜 함수는 DB마다 이름이 다릅니다. PostgreSQL은 `date_trunc`·`extract`·`interval` 산술을 씁니다.

| 문법 | 용도 |
| --- | --- |
| `date_trunc('month', d)` | 월 첫날로 내림 |
| `EXTRACT(YEAR FROM d)` | 연·월·요일 추출 |
| `d + INTERVAL '7 days'` | 날짜 더하기 |
| `d2 - d1` | 날짜 차이(일) |
| `a \|\| b` | 문자열 결합 |
| `UPPER / LOWER / TRIM / LENGTH` | 기본 가공 |
| `SUBSTRING(s FROM 1 FOR 3)` | 부분 문자열 |
| `split_part(s, ',', 2)` | 구분자로 n번째 조각 |
| `REPLACE(s, 'a', 'b')` | 치환 |

### 예제 21. 날짜 계산

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
SELECT date_trunc('month', DATE '2026-12-21')::date AS month_start,
       EXTRACT(YEAR FROM DATE '2026-12-21') AS yr,
       DATE '2026-12-21' + INTERVAL '10 days' AS plus10,
       DATE '2027-01-05' - DATE '2026-12-21' AS diff_days;
```

결과:

| month_start | yr | plus10 | diff_days |
| --- | --- | --- | --- |
| 2026-12-01 | 2026 | 2026-12-31 00:00:00 | 15 |

**해설** · `date_trunc`는 지정 단위로 내리고 `EXTRACT`는 숫자 한 조각을 뽑습니다. 날짜에서 날짜를 빼면 일수 정수가 나옵니다. `INTERVAL` 덧셈은 timestamp를 돌려줍니다.

### 예제 22. 문자열 가공

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
SELECT UPPER('sql') AS up,
       'Code' || '-' || 'Study' AS joined,
       SUBSTRING('PostgreSQL' FROM 1 FOR 4) AS head,
       split_part('a,b,c', ',', 2) AS second,
       REPLACE('2026-12-21', '-', '/') AS replaced,
       LENGTH('한글') AS len;
```

결과:

| up | joined | head | second | replaced | len |
| --- | --- | --- | --- | --- | --- |
| SQL | Code-Study | Post | b | 2026/12/21 | 2 |

**해설** · `LENGTH`는 바이트가 아니라 문자 수를 셉니다. `split_part`의 번호는 1부터 시작합니다.

## 7. 인덱스 · EXPLAIN

인덱스는 조회를 빠르게 하지만 쓰기 비용이 늘어납니다. `EXPLAIN`은 실행 계획만, `EXPLAIN ANALYZE`는 실제로 실행해 시간까지 보여 주므로 `INSERT/UPDATE/DELETE`에는 주의합니다.

| 문법 | 용도 |
| --- | --- |
| `CREATE INDEX i ON t(col)` | B-tree 인덱스 |
| `CREATE UNIQUE INDEX ...` | 유일성 보장 |
| `EXPLAIN SELECT ...` | 계획 확인 |
| `EXPLAIN (ANALYZE, BUFFERS) SELECT ...` | 실제 실행 통계 |
| `Seq Scan / Index Scan` | 전체 훑기 / 인덱스 사용 |
| `ANALYZE t` | 통계 갱신 |
| `Bitmap Index Scan → Bitmap Heap Scan` | 인덱스로 블록 위치를 모아 읽기 |
| `Rows Removed by Filter` | 조건에 걸려 버려진 행 수(ANALYZE 출력) |
| `Buffers: shared hit / read` | 메모리 적중·디스크 읽기 블록 수 |

### 예제 23. 인덱스 사용 확인

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
CREATE TEMP TABLE big AS SELECT g AS id, g % 100 AS k FROM generate_series(1, 20000) g;
CREATE UNIQUE INDEX big_id_idx ON big(id);
ANALYZE big;
EXPLAIN (COSTS OFF) SELECT * FROM big WHERE id = 500;
```

결과:

| QUERY PLAN |
| --- |
| Index Scan using big_id_idx on big |
|   Index Cond: (id = 500) |

**해설** · 유일 인덱스가 있는 `id` 조건은 `Index Scan`을 씁니다. 인덱스가 없으면 `Seq Scan`입니다. 작은 표에서는 전체 훑기가 더 쌀 수 있고, 같은 SQL도 통계·버전에 따라 `Index Scan`이 `Bitmap Heap Scan`으로 바뀔 수 있습니다. `EXPLAIN (ANALYZE, BUFFERS)`로 실행 시간·`Rows Removed by Filter`·`Buffers`를 비교하세요.

### 예제 24. 인덱스 없는 열 비교

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
CREATE TEMP TABLE big AS SELECT g AS id, g % 100 AS k FROM generate_series(1, 20000) g;
ANALYZE big;
EXPLAIN (COSTS OFF) SELECT * FROM big WHERE k = 7;
```

결과:

| QUERY PLAN |
| --- |
| Seq Scan on big |
|   Filter: (k = 7) |

**해설** · `k`에는 인덱스가 없어 표 전체를 읽는 `Seq Scan`과 `Filter`가 나타납니다.

## 8. 트랜잭션

트랜잭션은 여러 문장을 하나의 단위로 묶어 `COMMIT`하면 모두 반영하고 `ROLLBACK`하면 모두 취소합니다. `SAVEPOINT`로 일부만 되돌릴 수 있습니다. PostgreSQL은 `CREATE/ALTER/DROP` 같은 DDL도 트랜잭션 안에서 롤백됩니다. 암묵적 커밋을 일으키는 MariaDB·MySQL과 다른 점입니다.

| 문법 | 용도 |
| --- | --- |
| `BEGIN; ... COMMIT;` | 묶어서 확정 |
| `START TRANSACTION` | BEGIN과 같은 표준 표기 |
| `ROLLBACK;` | 전체 취소 |
| `SAVEPOINT s; ... ROLLBACK TO s;` | 부분 취소 |
| `SELECT ... FOR UPDATE` | 행 잠금 |

### 예제 25. DDL도 롤백된다

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
BEGIN;
CREATE TEMP TABLE tmp_x(a int);
INSERT INTO tmp_x VALUES (1);
ROLLBACK;
SELECT to_regclass('pg_temp.tmp_x') IS NULL AS table_gone;
```

결과:

| table_gone |
| --- |
| True |

**해설** · `ROLLBACK`이 표 생성까지 취소해 `tmp_x`가 존재하지 않습니다(`to_regclass`가 NULL). 이 동작은 PostgreSQL 기준이며 DDL이 자동 커밋되는 DBMS에서는 표가 남습니다.

### 예제 26. COMMIT과 SAVEPOINT

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ✅

```sql
CREATE TEMP TABLE acct(id int PRIMARY KEY, bal int);
INSERT INTO acct VALUES (1,100),(2,100);
BEGIN;
UPDATE acct SET bal = bal - 30 WHERE id = 1;
SAVEPOINT s1;
UPDATE acct SET bal = bal + 999 WHERE id = 2;
ROLLBACK TO s1;
UPDATE acct SET bal = bal + 30 WHERE id = 2;
COMMIT;
SELECT * FROM acct ORDER BY id;
```

결과:

| id | bal |
| --- | --- |
| 1 | 70 |
| 2 | 130 |

**해설** · `ROLLBACK TO s1`은 잘못된 `+999`만 취소하고 이전 변경은 유지합니다. 마지막에 `COMMIT`하여 이체(70/130)가 확정됩니다.

## 9. JSONB · ARRAY (PostgreSQL 전용)

`jsonb`는 인덱스를 지원하는 이진 JSON, 배열은 열 하나에 여러 값을 담는 타입입니다. 두 타입의 연산자는 DuckDB·SQLite와 호환되지 않습니다.

| 문법 | 용도 |
| --- | --- |
| `j -> 'k'` | JSON 값(jsonb) |
| `j ->> 'k'` | 텍스트 값 |
| `j @> '{"a":1}'` | 포함 여부 |
| `jsonb_build_object(k, v)` | 객체 만들기 |
| `jsonb_array_elements(j)` | 배열을 행으로 |
| `ARRAY[1,2,3]` | 배열 리터럴 |
| `x = ANY(arr)` | 배열에 포함 |
| `arr @> ARRAY[1]` | 배열 포함 |
| `unnest(arr) / array_agg(x)` | 행↔배열 변환 |

### 예제 27. JSONB 조회

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
CREATE TEMP TABLE ev(id int, payload jsonb);
INSERT INTO ev VALUES
 (1, '{"user":"kim","tags":["a","b"],"n":3}'),
 (2, '{"user":"lee","tags":["b"],"n":9}');
SELECT id, payload ->> 'user' AS usr, (payload ->> 'n')::int AS n
FROM ev WHERE payload @> '{"tags":["a"]}';
```

결과:

| id | usr | n |
| --- | --- | --- |
| 1 | kim | 3 |

**해설** · `->>`는 텍스트를 꺼내므로 숫자 비교 전에 `::int`로 캐스팅합니다. `@>`는 오른쪽 JSON을 포함하는 행만 고르며 GIN 인덱스를 쓸 수 있습니다.

### 예제 28. JSONB 펼치기

호환: PostgreSQL ✅ · DuckDB ❌ · SQLite ❌

```sql
SELECT jsonb_array_elements_text('["a","b","c"]'::jsonb) AS tag;
```

결과:

| tag |
| --- |
| a |
| b |
| c |

**해설** · `jsonb_array_elements_text`는 배열 원소마다 한 행을 만듭니다.

### 예제 29. ARRAY 연산

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
CREATE TEMP TABLE post(id int, tags text[]);
INSERT INTO post VALUES (1, ARRAY['sql','pg']), (2, ARRAY['py']);
SELECT id, array_length(tags, 1) AS n
FROM post WHERE 'pg' = ANY(tags);
```

결과:

| id | n |
| --- | --- |
| 1 | 2 |

**해설** · `= ANY(tags)`는 배열에 값이 있는 행을 찾습니다. `array_length(배열, 1)`은 1차원 길이입니다.

### 예제 30. unnest · array_agg

호환: PostgreSQL ✅ · DuckDB ✅ · SQLite ❌

```sql
SELECT x, COUNT(*) AS n
FROM unnest(ARRAY[3,1,3,2,3]) AS x
GROUP BY x ORDER BY x;
```

결과:

| x | n |
| --- | --- |
| 1 | 1 |
| 2 | 1 |
| 3 | 3 |

**해설** · `unnest`가 배열을 행으로 펼치므로 일반 `GROUP BY`를 쓸 수 있습니다. 반대로 `array_agg(x)`는 행을 배열로 모읍니다.

## 자주 하는 실수

| 증상 | 원인 | 해결 |
| --- | --- | --- |
| `column must appear in the GROUP BY clause` | 비집계 열이 `GROUP BY`에 없음 | 열을 `GROUP BY`에 추가하거나 집계 함수로 감쌉니다 |
| `= NULL`이 항상 빈 결과 | NULL은 `=`로 비교되지 않음 | `IS NULL`, `IS NOT NULL` |
| LEFT JOIN인데 행이 사라짐 | 오른쪽 열 조건을 `WHERE`에 둠 | 조건을 `ON`으로 옮김 |
| JOIN 후 합계가 부풀려짐 | 연결 키가 중복되어 행이 늘어남 | 먼저 집계 후 JOIN하거나 키 유일성을 확인 |
| `UPDATE`가 전체 행을 바꿈 | `WHERE` 누락 | 먼저 같은 `WHERE`로 `SELECT` 해보고 트랜잭션 안에서 실행 |
| `Seq Scan`이 계속 나옴 | 인덱스 없음·통계 오래됨·함수로 열을 감쌈 | `CREATE INDEX`, `ANALYZE`, `WHERE col = …` 형태로 작성 |

## 참고

- PostgreSQL 공식 문서: SQL Commands, Functions and Operators, Queries, Performance Tips, Transactions (postgresql.org/docs/17)
- KANT 교안 [28] PostgreSQL, [29] 기초문법, [30] 쿼리 최적화와 내용을 대조했고, 교안에 없는 PostgreSQL 전용 항목(ILIKE·JSONB·ARRAY·ON CONFLICT·RETURNING)은 공식 문서(SQL Commands, Functions and Operators)로 확인했습니다.
- 호환 표기는 이 저장소의 예제를 DuckDB 2.0과 SQLite 3 표준 라이브러리에서 실행한 결과입니다.

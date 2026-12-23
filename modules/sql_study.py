"""SQL 공부실의 단원별 읽기 자료와 PostgreSQL 치트시트 경로."""

from pathlib import Path


SQL_CHEATSHEET_PATH = (
    Path(__file__).resolve().parents[1]
    / "Study_SQL" / "Reference_CheatSheet" / "PostgreSQL_Cheat_Sheet.md"
)

SQL_STUDY_CONTENT: dict[str, str] = {
    "sql_1": """### 조회와 필터링

`SELECT`는 반환할 열, `FROM`은 원본 테이블, `WHERE`는 남길 행을 지정합니다. 조건이 참인 행만 통과하므로 NULL 비교에는 `IS NULL`을 사용합니다. `AND`가 `OR`보다 먼저 계산되므로 복합 조건에는 괄호를 사용하세요.

| 문법 | 용도 |
| --- | --- |
| `SELECT col AS alias` | 열 선택 및 별칭 |
| `WHERE x IN (a, b)` | 후보 값 중 하나와 일치 |
| `BETWEEN a AND b` | 양 끝을 포함한 범위 |
| `ORDER BY col DESC, id` | 내림차순 및 동점 정렬 |

**실습 예제** · 내장 고객 데이터에서 서울의 30세 미만 고객을 조회합니다.

```sql
SELECT customer_id, name, age
FROM customers
WHERE city = 'Seoul' AND age < 30
ORDER BY customer_id;
```

| customer_id | name | age |
| --- | --- | --- |
| 1 | 김철수 | 28 |
| 6 | 강서연 | 29 |

`WHERE`가 행을 줄이고 `SELECT`가 열을 줄입니다. 같은 방식으로 등급 조건을 추가할 수 있습니다.
""",
    "sql_2": """### INNER JOIN과 계산 열

각 테이블의 한 행이 무엇을 나타내는지 먼저 확인합니다. 주문은 고객 및 상품에 여러 건씩 연결될 수 있습니다. `ON`에 연결 키를 정확히 지정하면 주문에 고객명과 상품 정보를 붙일 수 있습니다.

| 문법 | 용도 |
| --- | --- |
| `JOIN t ON a.id = t.id` | 일치하는 행 결합 |
| `LEFT JOIN` | 왼쪽 행을 모두 유지 |
| `a.col` | 동일 이름의 열 구분 |
| `quantity * price AS amount` | 계산 결과에 이름 부여 |

```sql
SELECT o.order_id, c.name, p.product_name,
       o.quantity * p.price AS amount
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
WHERE o.order_id IN (1001, 1003)
ORDER BY o.order_id;
```

| order_id | name | product_name | amount |
| --- | --- | --- | --- |
| 1001 | 김철수 | 무선 마우스 | 50000 |
| 1003 | 김철수 | 커피 원두 1kg | 66000 |

두 주문에 대한 금액은 수량과 상품 단가의 곱입니다. 매출을 분석할 때는 완료 상태 필터를 추가합니다.
""",
    "sql_3": """### GROUP BY와 HAVING

`WHERE`에서 원본 행을 거르고 `GROUP BY`로 같은 키의 행들을 묶은 뒤 집계합니다. `HAVING`은 계산된 그룹을 거릅니다. `COUNT(*)`는 모든 행, `COUNT(col)`은 NULL이 아닌 값만 셉니다.

| 문법 | 용도 |
| --- | --- |
| `COUNT(*)` | 행 수 |
| `SUM(x)`, `AVG(x)` | 합계와 평균 |
| `GROUP BY key` | 그룹당 한 행 |
| `HAVING COUNT(*) >= n` | 집계 조건 |

```sql
SELECT city, COUNT(*) AS n, SUM(age) AS total_age
FROM customers
GROUP BY city
HAVING COUNT(*) >= 2
ORDER BY n DESC, city;
```

| city | n | total_age |
| --- | --- | --- |
| Seoul | 4 | 140 |
| Busan | 2 | 86 |

대구와 인천은 각각 한 명이어서 제외됩니다. 일반적으로 SELECT의 비집계 열은 GROUP BY에 포함합니다.
""",
    "sql_4": """### CTE와 LEFT JOIN

CTE는 `WITH 이름 AS (SELECT ...)`로 한 SQL문 안에 이름을 붙인 중간 결과입니다. 완료 주문만 먼저 집계하고 고객을 기준으로 LEFT JOIN하면 완료 주문이 없는 고객도 유지됩니다.

| 문법 | 용도 |
| --- | --- |
| `WITH cte AS (...)` | 계산 단계 이름 붙이기 |
| `LEFT JOIN cte ON ...` | 미일치 왼쪽 행을 NULL로 유지 |
| `COALESCE(x, 0)` | NULL에 기본값 적용 |

```sql
WITH counts AS (
    SELECT customer_id, COUNT(*) AS n
    FROM orders WHERE status = 'COMPLETED'
    GROUP BY customer_id
)
SELECT c.customer_id, c.name, COALESCE(n, 0) AS n
FROM customers c LEFT JOIN counts k
    ON c.customer_id = k.customer_id
WHERE c.customer_id IN (1, 3)
ORDER BY c.customer_id;
```

| customer_id | name | n |
| --- | --- | --- |
| 1 | 김철수 | 3 |
| 3 | 박민수 | 0 |

박민수는 취소 주문만 있습니다. 오른쪽 테이블의 조건을 JOIN 이후 WHERE에 두면 NULL 행을 제거할 수 있으므로 주의합니다.
""",
    "sql_5": """### 윈도우 순위와 동점

윈도우 함수는 행을 유지하면서 그룹 안의 순위나 통계를 계산합니다. `OVER` 안의 ORDER BY로 순위 기준을 정하며, 최종 출력 순서는 바깥 ORDER BY가 결정합니다.

| 문법 | 동점 처리 |
| --- | --- |
| `ROW_NUMBER() OVER (...)` | 각 행에 고유 번호 |
| `RANK() OVER (...)` | 공동 순위 이후 번호 건너뜀 |
| `DENSE_RANK() OVER (...)` | 공동 순위 이후 연속 번호 |

```sql
SELECT customer_id, city,
       RANK() OVER (ORDER BY city) AS r,
       DENSE_RANK() OVER (ORDER BY city) AS dr
FROM customers WHERE customer_id IN (2, 4, 7)
ORDER BY r, customer_id;
```

| customer_id | city | r | dr |
| --- | --- | --- | --- |
| 2 | Busan | 1 | 1 |
| 7 | Busan | 1 | 1 |
| 4 | Incheon | 3 | 2 |

같은 도시가 공동 1위입니다. 매출 순위에서는 먼저 고객별 매출을 집계한 후 금액을 내림차순 정렬 기준으로 사용합니다.
""",
    "sql_6": """### 누적합과 이전 행 비교

`SUM`에 OVER를 붙이면 개별 행과 누적합을 함께 얻을 수 있습니다. `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`는 처음부터 현재 행까지를 지정합니다. 날짜가 같은 경우 주문 ID를 두 번째 정렬 키로 사용하면 순서를 확정할 수 있습니다.

| 문법 | 용도 |
| --- | --- |
| `SUM(x) OVER (ORDER BY ...)` | 누적 합계 |
| `LAG(x, 1)` | 이전 행 값 (기본 NULL) |
| `LEAD(x, 1)` | 다음 행 값 |

```sql
SELECT order_id, quantity,
       SUM(quantity) OVER (ORDER BY order_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_qty,
       LAG(quantity) OVER (ORDER BY order_id) AS previous_qty
FROM orders WHERE order_id IN (1001, 1002, 1003)
ORDER BY order_id;
```

| order_id | quantity | running_qty | previous_qty |
| --- | --- | --- | --- |
| 1001 | 2 | 2 | NULL |
| 1002 | 1 | 3 | 2 |
| 1003 | 3 | 6 | 1 |

첫 행에는 이전 값이 없습니다. 수량 대신 주문 금액을 사용하면 누적 매출과 직전 주문 금액을 얻습니다.
""",
    "sql_7": """### 다단계 CTE와 그룹별 Top-1

`PARTITION BY`는 그룹별로 윈도우 계산을 다시 시작합니다. 윈도우 결과는 같은 SELECT의 WHERE에서 필터링할 수 없으므로 다음 CTE 또는 바깥 SELECT에서 조건을 적용합니다.

| 문법 | 용도 |
| --- | --- |
| `WITH a AS (...), b AS (...)` | 단계별 계산 |
| `ROW_NUMBER() OVER (PARTITION BY g ORDER BY x DESC, id)` | 그룹마다 한 건 선택 |
| `SUM(x) OVER (PARTITION BY g)` | 그룹 전체 합계 |

```sql
WITH ranked AS (
    SELECT product_id, category, price,
           ROW_NUMBER() OVER (PARTITION BY category
               ORDER BY price DESC, product_id) AS rn,
           ROUND(100.0 * price / SUM(price) OVER (PARTITION BY category), 1) AS pct
    FROM products
)
SELECT category, product_id, price, pct
FROM ranked WHERE rn = 1 ORDER BY category;
```

| category | product_id | price | pct |
| --- | --- | --- | --- |
| Electronics | 105 | 350000 | 75.4 |
| Food | 103 | 22000 | 59.5 |
| Living | 107 | 32000 | 64.0 |

각 카테고리 가격 합계 대비 가장 비싼 상품의 비중입니다. 매출 비중으로 확장할 때 상품별 완료 주문 매출을 먼저 계산합니다.
""",
    "sql_8": """### 서브쿼리로 평균 초과 행 조회

스칼라 서브쿼리는 한 행의 한 값을 반환합니다. `AVG`는 NULL을 제외하여 평균을 계산하며, 비교 대상과 평균의 모집단을 동일하게 유지해야 합니다.

| 문법 | 용도 |
| --- | --- |
| `x > (SELECT AVG(x) FROM t)` | 단일 집계값과 비교 |
| `x IN (SELECT key FROM t)` | 후보 집합 비교 |
| `EXISTS (SELECT 1 FROM t WHERE ...)` | 관련 행 존재 여부 |

```sql
SELECT product_id, price
FROM products
WHERE price > (SELECT AVG(price) FROM products)
ORDER BY price DESC, product_id;
```

| product_id | price |
| --- | --- |
| 105 | 350000 |
| 102 | 89000 |

전체 가격 평균은 약 78714.29입니다. 매출 문제에서는 완료 주문의 금액을 구성한 CTE를 양쪽에서 참조합니다.
""",
    "sql_9": """### JOIN 후 데이터 정합성 검증

원본 행 수, 결합 후 행 수, 고유 ID 수를 비교하여 누락이나 중복 증식을 찾습니다. 원본 자체가 주문 ID당 한 행이어야 이 검사가 유효합니다. LEFT JOIN으로 미일치 키를 별도로 확인할 수 있습니다.

| 문법 | 용도 |
| --- | --- |
| `COUNT(*)` | 전체 행 수 |
| `COUNT(DISTINCT id)` | 서로 다른 ID 수 |
| `LEFT JOIN ... WHERE right.id IS NULL` | 미일치 확인 |

```sql
SELECT COUNT(*) AS joined_count,
       COUNT(DISTINCT o.order_id) AS distinct_orders,
       COUNT(c.customer_id) AS matched_customers
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id;
```

| joined_count | distinct_orders | matched_customers |
| --- | --- | --- |
| 12 | 12 | 12 |

전체 12건이 고객과 일치하고 주문 ID가 중복되지 않았습니다. 실제 문제는 완료 주문을 기준으로 고객과 상품 두 키를 검증합니다.
""",
    "sql_10": """### 그룹별 상위 순위와 전체 분모

`DENSE_RANK`는 같은 금액을 같은 순위로 처리합니다. 그룹별 전체 합계를 상위 순위 필터링 전에 계산해야 정확한 비중을 얻습니다. `NULLIF(분모, 0)`을 사용하면 분모가 0일 때 NULL을 반환합니다.

| 문법 | 용도 |
| --- | --- |
| `DENSE_RANK() OVER (PARTITION BY g ORDER BY x DESC)` | 동점 포함 그룹별 순위 |
| `SUM(x) OVER (PARTITION BY g)` | 전체 그룹 분모 |
| `ROUND(100.0 * x / NULLIF(total, 0), 2)` | 백분율 계산 |

```sql
WITH ranked AS (
    SELECT city, customer_id, age,
           DENSE_RANK() OVER (PARTITION BY city ORDER BY age DESC) AS r,
           ROUND(100.0 * age / NULLIF(SUM(age) OVER (PARTITION BY city), 0), 2) AS pct
    FROM customers
)
SELECT customer_id, age, r, pct
FROM ranked WHERE city = 'Seoul' AND r <= 2
ORDER BY r, customer_id;
```

| customer_id | age | r | pct |
| --- | --- | --- | --- |
| 3 | 45 | 1 | 32.14 |
| 8 | 38 | 2 | 27.14 |

분모는 서울 고객 네 명의 나이 합계 140입니다. 실제 문제에서는 도시·상품별 매출을 먼저 계산하고 같은 방식으로 순위와 비중을 구합니다.
""",
}

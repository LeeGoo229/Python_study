/*
[Lv2_SQL_1207_Query_Optimization.sql]
DS Lv2 쿼리 최적화 — 실행계획(EXPLAIN) · 복수 JOIN 정확성 · 중간결과테이블 4종(Subquery/CTE/VIEW/Temp) · 윈도우 함수 · 인덱스 성능 비교

▶ [중요] Query Tool 탭 사용 시 주의사항
- 이 실습은 기존 연습 테이블과 섞이지 않도록 전용 스키마 `query_lab` 안에 테이블을 생성합니다.
- `SET search_path TO query_lab;` 설정은 "현재 열려 있는 Query Tool 탭(세션)"에만 유지됩니다.
  pgAdmin에서 새 탭을 열었거나 DB 연결이 끊겼다면 맨 위의 `SET search_path TO query_lab;` 줄을 먼저 다시 실행하세요.
- `EXPLAIN (ANALYZE, BUFFERS)` 는 쿼리를 "실제로 끝까지 실행"합니다.
  INSERT/UPDATE/DELETE 실행계획을 실측할 때는 반드시 `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;` 으로 감싸야 합니다.
*/


-- ============================================================================
-- 1. query_lab 실습 환경 구축 & 기초 데이터 입력 (PostgreSQL)
-- ============================================================================

-- 1-1. 전용 스키마 생성 및 현재 세션 기본 경로 지정
CREATE SCHEMA IF NOT EXISTS query_lab;
SET search_path TO query_lab;

-- 1-2. 4개 실습 테이블 생성 (customers → products → orders → order_items)
CREATE TABLE IF NOT EXISTS customers (
    customer_id   INTEGER     PRIMARY KEY,
    customer_name VARCHAR(30) NOT NULL,
    region        VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id   INTEGER     PRIMARY KEY,
    product_name VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id    INTEGER     PRIMARY KEY,
    customer_id INTEGER     NOT NULL REFERENCES customers(customer_id),
    order_date  DATE        NOT NULL,
    status      VARCHAR(20) NOT NULL
        CHECK (status IN ('completed', 'cancelled'))
    -- CHECK (...): 데이터를 INSERT하거나 UPDATE할 때 괄호 안의 조건식이 참인지 검사합니다.
    -- status IN ('completed', 'cancelled'): status 값이 'completed' 또는 'cancelled' 둘 중 하나인지 확인합니다.
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id   INTEGER        REFERENCES orders(order_id),
    product_id INTEGER        REFERENCES products(product_id),
    quantity   INTEGER        NOT NULL CHECK (quantity > 0),      -- 수량은 1 이상
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),   -- 단가는 0 이상
    PRIMARY KEY (order_id, product_id)                            -- 복합 기본키 (한 주문에 같은 상품 중복 행 방지)
);

-- 1-3. 기초 데이터 입력 (ON CONFLICT DO NOTHING: 재실행해도 중복 PK 에러 없이 안전)
INSERT INTO customers (customer_id, customer_name, region)
VALUES
    (1, '민수', '서울'),
    (2, '서연', '서울'),
    (3, '지훈', '부산'),
    (4, '유진', '부산')   -- ※ 4번 '유진'은 주문 이력이 없는 미구매 고객 (LEFT JOIN 실습용)
ON CONFLICT (customer_id) DO NOTHING;

INSERT INTO products (product_id, product_name)
VALUES
    (101, 'SQL 입문'),
    (102, 'Python 입문'),
    (103, '통계 입문')
ON CONFLICT (product_id) DO NOTHING;

INSERT INTO orders (order_id, customer_id, order_date, status)
VALUES
    (1, 1, DATE '2026-01-05', 'completed'),
    (2, 2, DATE '2026-01-20', 'completed'),
    (3, 1, DATE '2026-02-05', 'completed'),
    (4, 3, DATE '2026-02-20', 'completed'),
    (5, 1, DATE '2026-03-05', 'completed'),
    (6, 2, DATE '2026-03-20', 'completed'),
    (7, 3, DATE '2026-03-25', 'cancelled')  -- ※ 7번 주문은 취소('cancelled') 주문
ON CONFLICT (order_id) DO NOTHING;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
VALUES
    (1, 101, 1,  50),
    (1, 102, 1,  50),
    (2, 103, 2, 100),
    (3, 101, 2,  50),
    (4, 102, 2,  50),
    (5, 103, 1, 100),
    (6, 101, 1,  50),
    (6, 102, 1,  50),
    (7, 103, 9, 100)   -- ※ 취소 주문의 상세 (매출 집계 시 제외되어야 함)
ON CONFLICT (order_id, product_id) DO NOTHING;

-- 1-4. 입력된 4개 테이블 확인
SELECT * FROM customers   ORDER BY customer_id;
SELECT * FROM products    ORDER BY product_id;
SELECT * FROM orders      ORDER BY order_id;
SELECT * FROM order_items ORDER BY order_id, product_id;


-- ============================================================================
-- 2. 실행계획 기초 — EXPLAIN vs EXPLAIN (ANALYZE, BUFFERS)
-- ============================================================================
-- EXPLAIN: 실제로 쿼리를 돌리지 않고, PostgreSQL 옵티마이저의 "예상 실행 계획(cost)"만 확인
EXPLAIN
SELECT *
FROM orders
WHERE customer_id = 1;

-- EXPLAIN (ANALYZE, BUFFERS): 쿼리를 "실제로 실행"한 뒤 소요 시간(actual time ms), 실제 행 수(rows),
-- 메모리/디스크 블록 사용량(Buffers shared hit/read)을 출력
-- ※ 작은 테이블(7행)에서는 인덱스를 타는 것보다 처음부터 끝까지 읽는 Seq Scan 이 더 빠르고 정상입니다!
EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM orders
WHERE customer_id = 1;


-- ============================================================================
-- 3. 복수 테이블 결합과 데이터 정확성 (Granularity & JOIN 함정 예방)
-- ============================================================================

-- 3-1. 고객별 구매 상세 만들기 (4개 테이블 INNER JOIN)
-- 비즈니스 요구: 완료된('completed') 주문에 대해 누가, 언제, 어떤 상품을, 얼마에 구매했는지 확인
SELECT
    c.customer_name,
    o.order_id,
    o.order_date,
    p.product_name,
    i.quantity,
    i.unit_price,
    i.quantity * i.unit_price AS line_sales
FROM customers AS c
JOIN orders AS o
    ON c.customer_id = o.customer_id
		JOIN order_items AS i
    		ON o.order_id = i.order_id
				JOIN products AS p
    				ON i.product_id = p.product_id
WHERE o.status = 'completed'
ORDER BY o.order_id ASC, i.product_id ASC;

-- 3-2. [주의] JOIN 이후 COUNT(*)가 실제 주문 건수와 다른 이유 (1:N 결합으로 행 단위 변화)
-- 완료 주문 1·6은 상품이 2개씩이므로 JOIN 후 행 수(joined_rows)는 8행이지만, 실제 주문 수(completed_orders)는 6건!
SELECT
    COUNT(*)                       AS joined_rows,       -- 8행 (주문 상세 행 기준)
    COUNT(DISTINCT o.order_id)     AS completed_orders,  -- 6건 (고유 주문 ID 기준)
    SUM(i.quantity * i.unit_price) AS total_sales        -- 700.00 (매출 합계)
FROM orders AS o
JOIN order_items AS i
    ON o.order_id = i.order_id
WHERE o.status = 'completed';

-- 3-3. 분석용 기준 데이터 — 주문별 매출 VIEW 만들기 (주문 1건 = 1행 단위로 요약)
--      CREATE OR REPLACE VIEW: 같은 이름의 뷰가 이미 있으면 오류 없이 새 정의로 교체합니다.
CREATE OR REPLACE VIEW completed_order_sales AS
SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    SUM(i.quantity * i.unit_price) AS order_sales
FROM orders AS o
JOIN order_items AS i
    ON o.order_id = i.order_id
WHERE o.status = 'completed'
GROUP BY
    o.order_id,
    o.customer_id,
    o.order_date;

-- SELECT * FROM completed_order_sales ORDER BY order_id;  -- (주문 6건, 매출 합계 700.00 확인)

-- 3-4. [잘못된 결합 함정] 이미 주문 단위로 집계한 VIEW를 order_items(1:N)와 다시 JOIN하면?
--      주문 1(매출 100)과 주문 6(매출 100)이 상세 2행씩과 만나 두 번씩 더해져 700 → 900으로 부풀려짐!
SELECT SUM(s.order_sales) AS wrong_total
FROM completed_order_sales AS s
JOIN order_items AS i
    ON s.order_id = i.order_id;

-- 3-5. [LEFT JOIN 함정] 필터 조건 위치 비교 — 구매하지 않은 고객(4번 유진)도 포함하기
-- 비즈니스 요구: 모든 고객(1~4)을 표시하고, 2026년 3월 완료 주문이 있으면 주문 ID를 함께 표시
-- (X) 잘못된 쿼리: 우측 테이블(o) 조건을 WHERE에 적으면 주문이 NULL인 유진(4), 3월 주문 없는 지훈(3)이 다 잘려버림!
SELECT
    c.customer_id,
    c.customer_name,
    o.order_id
FROM customers AS c
LEFT JOIN orders AS o
    ON c.customer_id = o.customer_id
WHERE o.status = 'completed'
  AND o.order_date >= DATE '2026-03-01'
  AND o.order_date <  DATE '2026-04-01'
ORDER BY c.customer_id ASC, o.order_id ASC;

-- (O) 올바른 쿼리: LEFT JOIN에서 "연결할 우측 테이블 필터 조건"은 반드시 ON 절 안에 작성!
--     모든 고객 1(민수-5), 2(서연-6), 3(지훈-NULL), 4(유진-NULL) 모두 유지됨!
SELECT
    c.customer_id,
    c.customer_name,
    o.order_id
FROM customers AS c
LEFT JOIN orders AS o
    ON c.customer_id = o.customer_id
   AND o.status = 'completed'
   AND o.order_date >= DATE '2026-03-01'
   AND o.order_date <  DATE '2026-04-01'
ORDER BY c.customer_id ASC, o.order_id ASC;


-- ============================================================================
-- 4. [중간결과테이블] 활용 4가지 방법 비교 — Subquery · CTE · VIEW · Temp Table
-- ============================================================================
/*
[과제 핵심 요구]
- 비즈니스 요구: "완료된('completed') 주문의 매출을 고객별로 합산하고, 누적 구매금액이 250 이상인 고객 찾기"
- 예상 결과 (동일한 2행이 4가지 방법 모두에서 출력되어야 합니다):
    1) customer_id = 1 (민수) → total_sales = 300.00 (주문 1: 100 + 주문 3: 100 + 주문 5: 100)
    2) customer_id = 2 (서연) → total_sales = 300.00 (주문 2: 200 + 주문 6: 100)
*/

-- ----------------------------------------------------------------------------
-- [방법 1] 중첩 서브쿼리 (Nested Subquery — FROM절 파생 테이블)
--   장점: 별도 객체(View/Temp Table)를 만들지 않고 한 문장으로 실행 가능
--   단점: 단계가 깊어질수록 안쪽에서 바깥쪽으로 거꾸로 읽어야 해서 가독성·유지보수성 저하
-- ----------------------------------------------------------------------------
SELECT
    customer_id,
    total_sales
FROM (
    SELECT
        customer_id,
        SUM(order_sales) AS total_sales
    FROM (
        SELECT
            o.order_id,
            o.customer_id,
            SUM(i.quantity * i.unit_price) AS order_sales
        FROM orders AS o
        JOIN order_items AS i
            ON o.order_id = i.order_id
        WHERE o.status = 'completed'
        GROUP BY o.order_id, o.customer_id
    ) AS order_summary
    GROUP BY customer_id
) AS customer_summary
WHERE total_sales >= 250
ORDER BY customer_id ASC;

-- ----------------------------------------------------------------------------
-- [방법 2] CTE (Common Table Expression — WITH 절로 계산 단계마다 이름 부여)
--   장점: 위에서 아래로 자연스럽게 읽혀 복잡한 분석 쿼리 구조화에 최고
--   특징: PostgreSQL 옵티마이저는 단일 참조 비재귀 CTE를 서브쿼리처럼 인라인(최적화)할 수 있으며,
--         여러 번 재사용 시 필요하면 WITH name AS MATERIALIZED (...) 로 중간결과 구체화를 제어할 수 있음
-- ----------------------------------------------------------------------------
WITH order_summary AS (
    SELECT
        o.order_id,
        o.customer_id,
        SUM(i.quantity * i.unit_price) AS order_sales
    FROM orders AS o
    JOIN order_items AS i
        ON o.order_id = i.order_id
    WHERE o.status = 'completed'
    GROUP BY o.order_id, o.customer_id
),
customer_summary AS (
    SELECT
        customer_id,
        SUM(order_sales) AS total_sales
    FROM order_summary
    GROUP BY customer_id
)
SELECT
    customer_id,
    total_sales
FROM customer_summary
WHERE total_sales >= 250
ORDER BY customer_id ASC;

-- ----------------------------------------------------------------------------
-- [방법 3] VIEW 활용 (3-3에서 생성한 영구 논리 뷰 `completed_order_sales` 재사용)
--   장점: 팀/여러 리포트에서 "완료 주문 매출" 정의를 매번 다시 쓰지 않고 일관되게 재사용 가능
--   특징: 데이터를 물리적으로 저장하지 않는 "저장된 SELECT 정의"이므로 항상 최신 원본 데이터를 반영
-- ----------------------------------------------------------------------------
SELECT
    customer_id,
    SUM(order_sales) AS total_sales
FROM completed_order_sales
GROUP BY customer_id
HAVING SUM(order_sales) >= 250
ORDER BY customer_id ASC;

-- ----------------------------------------------------------------------------
-- [방법 4] TEMP TABLE (임시 테이블 — 현재 세션에만 중간 결과를 물리적으로 저장)
--   장점: 아주 큰 데이터를 한 번 집계해 임시 테이블에 저장해 두고 여러 후속 쿼리에서 반복 조회하거나
--         인덱스를 붙여 분석할 때 유리 (현재 연결 종료 시 자동 삭제)
-- ----------------------------------------------------------------------------
-- 4-4-A. 기초 TEMP TABLE 생성 문법 2가지 비교 (완료 주문 복사 예시)
DROP TABLE IF EXISTS pg_temp.my_temp_table;
DROP TABLE IF EXISTS pg_temp.my_temp_table2;

-- 임시 테이블 생성 문법 1 (SELECT ... INTO TEMP TABLE)
SELECT *
INTO TEMP TABLE my_temp_table
FROM orders
WHERE status = 'completed';

-- 임시 테이블 생성 문법 2 (CREATE TEMP TABLE ... AS SELECT — 표준 권장)
CREATE TEMP TABLE my_temp_table2 AS
SELECT *
FROM orders
WHERE status = 'completed';

SELECT * FROM pg_temp.my_temp_table ORDER BY order_id ASC;

-- 4-4-B. TEMP TABLE 로 동일한 비즈니스 요구(누적 구매금액 >= 250 고객) 구현
DROP TABLE IF EXISTS pg_temp.temp_order_summary;

CREATE TEMP TABLE temp_order_summary AS
SELECT
    o.order_id,
    o.customer_id,
    SUM(i.quantity * i.unit_price) AS order_sales
FROM orders AS o
JOIN order_items AS i
    ON o.order_id = i.order_id
WHERE o.status = 'completed'
GROUP BY o.order_id, o.customer_id;

SELECT
    customer_id,
    SUM(order_sales) AS total_sales
FROM pg_temp.temp_order_summary
GROUP BY customer_id
HAVING SUM(order_sales) >= 250
ORDER BY customer_id ASC;


-- ============================================================================
-- 5. 윈도우 함수 (Window Functions — 행을 줄이지 않고 집계·순위·비율·추이 계산)
-- ============================================================================

-- 5-1. 일반 집계(GROUP BY) vs 윈도우 함수(OVER (PARTITION BY ...)) 비교
-- 일반 집계: 고객 3명 → 결과 3행으로 행 수가 축소됨 (개별 order_id는 함께 볼 수 없음)
SELECT
    customer_id,
    SUM(order_sales) AS customer_sales
FROM completed_order_sales
GROUP BY customer_id
ORDER BY customer_id ASC;

-- 윈도우 함수: 6건의 개별 주문 행을 그대로 유지한 채, 각 주문 옆에 해당 고객의 총 매출을 나란히 표시!
SELECT
    order_id,
    customer_id,
    order_sales,
    SUM(order_sales) OVER (
        PARTITION BY customer_id
    ) AS customer_sales
FROM completed_order_sales
ORDER BY customer_id ASC, order_id ASC;

-- 5-2. ROW_NUMBER · RANK · DENSE_RANK — 동점(고객 1=300, 고객 2=300) 처리 방식 비교
--      - ROW_NUMBER : 동점이어도 1, 2, 3 고유 일련번호 부여 (ORDER BY 마지막에 tie-breaker 열 권장)
--      - RANK       : 동점 1등 2명이면 다음 등수는 3등 (1, 1, 3)
--      - DENSE_RANK : 동점 1등 2명이어도 다음 등수는 빈틈없이 2등 (1, 1, 2)
WITH customer_sales AS (
    SELECT
        customer_id,
        SUM(order_sales) AS total_sales
    FROM completed_order_sales
    GROUP BY customer_id
)
SELECT
    customer_id,
    total_sales,
    ROW_NUMBER() OVER (ORDER BY total_sales DESC, customer_id ASC) AS row_no,
    RANK()       OVER (ORDER BY total_sales DESC)                  AS sales_rank,
    DENSE_RANK() OVER (ORDER BY total_sales DESC)                  AS dense_sales_rank
FROM customer_sales
ORDER BY total_sales DESC, customer_id ASC;

-- 5-3. [실무 최빈출 Top-N] 윈도우 계산 결과로 필터링하기 — 고객별 가장 최근 완료 주문 1건 조회
--      ※ WHERE절에는 윈도우 함수를 직접 쓸 수 없으므로, CTE/서브쿼리로 rn을 먼저 계산한 뒤 바깥 WHERE rn = 1 로 거릅니다.
WITH ranked_orders AS (
    SELECT
        order_id,
        customer_id,
        order_date,
        order_sales,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY order_date DESC, order_id DESC
        ) AS rn
    FROM completed_order_sales
)
SELECT
    customer_id,
    order_id,
    order_date,
    order_sales
FROM ranked_orders
WHERE rn = 1
ORDER BY customer_id ASC;

-- 5-4. SUM OVER () — 전체 대비 고객별 매출 기여도(%) 계산
--      OVER () 괄호 안이 비어 있으면 파티션 나누기 없이 전체 행 합계를 구합니다.
--      NULLIF(..., 0): 혹시 전체 매출이 0일 때 ZeroDivisionError를 막아주는 안전장치
WITH customer_sales AS (
    SELECT
        customer_id,
        SUM(order_sales) AS total_sales
    FROM completed_order_sales
    GROUP BY customer_id
)
SELECT
    customer_id,
    total_sales,
    SUM(total_sales) OVER () AS overall_sales,
    ROUND(
        100.0 * total_sales / NULLIF(SUM(total_sales) OVER (), 0),
        2
    ) AS sales_share_pct
FROM customer_sales
ORDER BY customer_id ASC;

-- 5-5. 누적합 (Running Total) — 월별 매출과 월까지 누적 매출
--      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: 맨 첫 행(월)부터 현재 행(월)까지 합산
WITH monthly_sales AS (
    SELECT
        DATE_TRUNC('month', order_date)::date AS sales_month,
        SUM(order_sales) AS monthly_sales
    FROM completed_order_sales
    GROUP BY DATE_TRUNC('month', order_date)::date
)
SELECT
    sales_month,
    monthly_sales,
    SUM(monthly_sales) OVER (
        ORDER BY sales_month ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_sales
FROM monthly_sales
ORDER BY sales_month ASC;

-- 5-6. LAG — 현재 행 기준으로 이전 행(전월) 값을 가져와 전월 대비 매출 증감률(%) 계산
WITH monthly_sales AS (
    SELECT
        DATE_TRUNC('month', order_date)::date AS sales_month,
        SUM(order_sales) AS monthly_sales
    FROM completed_order_sales
    GROUP BY DATE_TRUNC('month', order_date)::date
),
compared AS (
    SELECT
        sales_month,
        monthly_sales,
        LAG(monthly_sales) OVER (
            ORDER BY sales_month ASC
        ) AS previous_sales
    FROM monthly_sales
)
SELECT
    sales_month,
    monthly_sales,
    previous_sales,
    monthly_sales - previous_sales AS sales_change,
    ROUND(
        100.0 * (monthly_sales - previous_sales) / NULLIF(previous_sales, 0),
        2
    ) AS growth_rate_pct
FROM compared
ORDER BY sales_month ASC;

-- 5-7. 이동평균 (Moving Average) — 직전 1개월 + 현재 월 = 최근 2개월 이동평균
WITH monthly_sales AS (
    SELECT
        DATE_TRUNC('month', order_date)::date AS sales_month,
        SUM(order_sales) AS monthly_sales
    FROM completed_order_sales
    GROUP BY DATE_TRUNC('month', order_date)::date
)
SELECT
    sales_month,
    monthly_sales,
    ROUND(
        AVG(monthly_sales) OVER (
            ORDER BY sales_month ASC
            ROWS BETWEEN 1 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS moving_avg_2months
FROM monthly_sales
ORDER BY sales_month ASC;


-- ============================================================================
-- 6. 인덱스 생성 전후 실행계획 비교 (10만 행 orders_perf 실습)
-- ============================================================================

-- 6-1. 실습용 10만 행 테이블 생성 및 대량 더미 데이터 적재
CREATE TABLE IF NOT EXISTS orders_perf (
    order_id    INTEGER        PRIMARY KEY,
    customer_id INTEGER        NOT NULL,
    order_date  DATE           NOT NULL,
    amount      NUMERIC(12, 2) NOT NULL
);

INSERT INTO orders_perf (order_id, customer_id, order_date, amount)
SELECT
    g,
    (g % 1000) + 1,
    DATE '2026-01-01' + (g % 365),
    ((g % 100) + 1) * 10
FROM generate_series(1, 100000) AS s(g)
ON CONFLICT (order_id) DO NOTHING;

-- ANALYZE: 옵티마이저가 최적의 실행계획을 세우도록 테이블 통계 정보(행 수·분포) 갱신
ANALYZE orders_perf;

-- 6-2. [인덱스 생성 전] customer_id = 42 조회 → 행 Seq Scan(10만 행 전체 스캔) 예상
--					   99900 행 제거 → 계획시간=0.891ms, 실행시간=3.699ms
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, customer_id, amount
FROM orders_perf
WHERE customer_id = 42;

-- 6-3. customer_id 인덱스 생성 후 통계 정보 갱신
CREATE INDEX IF NOT EXISTS idx_orders_perf_customer
ON orders_perf(customer_id);

ANALYZE orders_perf;

-- 6-4. [인덱스 생성 후] 동일한 조건 실행계획 확인 → Index Scan / Bitmap Index Scan 
--					   99900 행 제거 → 계획시간=1.572ms, 실행시간=0.166ms → Buffers·실행시간 대폭 감소 확인!
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, customer_id, amount
FROM orders_perf
WHERE customer_id = 42;

-- 6-5. 인덱스가 있는 상태에서 FROM절 서브쿼리 vs 일반 CTE 실행계획 비교
--      핵심 검증: PostgreSQL이 바깥 WHERE(customer_id = 42)을 안쪽으로 밀어 넣어 둘 다 인덱스를 타는가?
--
-- [1] 실측 실행 결과 비교 (10만 행 orders_perf, idx_orders_perf_customer 인덱스 존재)
--   ┌──────────────────────┬──────────────────┬──────────────────┬──────────────────┬────────────────────────────────┐
--   │ 구분                 │ 계획시간(Planning)│ 실행시간(Exec)   │ 총 시간(합계)    │ 실제 적용된 실행계획(예상/구조)│
--   ├──────────────────────┼──────────────────┼──────────────────┼──────────────────┼────────────────────────────────┤
--   │ 6-2. 인덱스 전(Seq)  │     0.891 ms     │     3.699 ms     │     4.590 ms     │ Seq Scan (99,900행 필터 제거)  │
--   │ 6-4. 인덱스 후(단일) │     1.572 ms     │     0.166 ms     │     1.738 ms     │ Bitmap Heap / Index Scan       │
--   │ 6-5 A. FROM 서브쿼리 │     0.132 ms     │     0.156 ms     │     0.288 ms     │ 조건 푸시다운 → 인덱스 스캔    │
--   │ 6-5 B. 일반 CTE      │     0.086 ms     │     0.175 ms     │     0.261 ms     │ CTE 인라이닝 → 인덱스 스캔     │
--   └──────────────────────┴──────────────────┴──────────────────┴──────────────────┴────────────────────────────────┘
--   ※ 6-4의 계획시간(1.572 ms)이 다소 길었던 이유는 인덱스 생성 + ANALYZE 직후 첫 쿼리라 카탈로그/통계 메타데이터를
--      처음 캐시에 적재했기 때문이며, 이후 6-5 A·B에서는 캐시가 워밍업되어 계획시간이 0.08~0.13 ms 수준으로 안정됨.
--
-- [2] 결과 차이 분석: 왜 FROM절 서브쿼리와 일반 CTE의 실행 속도가 거의 똑같을까?
--   1) 결론부터 보면, 실행시간(0.156 ms vs 0.175 ms, 차이 0.019 ms)과 총 시간(0.288 ms vs 0.261 ms)은 사실상 동일합니다.
--      이 정도의 0.02~0.03 ms 차이는 쿼리 구조의 우열이 아니라 실행 순간의 CPU 스케줄링·OS/버퍼 캐시 상태에 따른 미세 오차입니다.
--   2) A(FROM절 서브쿼리) — 조건 하향 추진(Predicate Pushdown / Subquery Flattening):
--      · 바깥 SELECT의 `WHERE customer_id = 42` 조건을 옵티마이저가 서브쿼리 안쪽 `orders_perf`로 바로 밀어 넣습니다.
--      · 따라서 10만 행 전체를 먼저 뽑지 않고, 처음부터 인덱스(`idx_orders_perf_customer`)로 해당 고객 100행만 바로 찾습니다.
--   3) B(일반 CTE) — CTE 인라이닝(CTE Inlining, PostgreSQL 12+ 기본 동작):
--      · 과거 PostgreSQL 11 이하에서는 `WITH`절이 무조건 임시 결과를 먼저 만드는 '최적화 장벽(Optimization Fence)'이라
--        10만 행을 전부 읽은 뒤 바깥에서 필터링해 성능이 크게 떨어지곤 했습니다.
--      · 하지만 PostgreSQL 12 이상(현행 v18 포함)에서는 재귀(`RECURSIVE`)가 아니고, 부수효과가 없으며,
--        본문에서 1회 참조되는 일반 CTE는 옵티마이저가 자동으로 서브쿼리처럼 펼쳐서 합치는 '인라이닝(Inlining)'을 수행합니다.
--      · 그 결과 B 역시 바깥의 `WHERE customer_id = 42`가 안쪽 `orders_perf`로 전달되어 A와 완전히 같은 인덱스 스캔 계획을 생성합니다.
--   4) 실행계획(EXPLAIN ANALYZE)에서 확인하는 결정적 증거:
--      · B(일반 CTE)의 실행계획 트리에 `CTE Scan on s` 노드가 보이지 않고, A와 마찬가지로
--        `Bitmap Heap Scan on orders_perf` (또는 `Index Scan using idx_orders_perf_customer`)만 뜬다면
--        옵티마이저가 CTE를 성공적으로 인라이닝해 인덱스를 탔다는 증거입니다. (6-2의 3.699 ms 대비 약 21~24배 빠른 수준 유지)
--
-- [3] 언제 두 방식(또는 CTE 옵션)의 차이가 커질까? — 실무 선택 기준
--   1) 강제 구체화(`WITH s AS MATERIALIZED (...)`)를 걸면?
--      · 옵티마이저가 인라이닝을 하지 않고 먼저 CTE 내부(`SELECT ... FROM orders_perf` 10만 행 전체)를
--        `Seq Scan`으로 메모리에 저장(`CTE Scan`)한 뒤 바깥에서 `customer_id = 42`를 걸러내므로 인덱스 효과가 사라집니다.
--   2) 실무 작성 가이드:
--      · 단순 1회 조회/단계 분리: FROM 서브쿼리와 일반 CTE 성능이 동일하므로 **가독성이 좋은 일반 CTE(`WITH`)** 사용 권장.
--      · 동일한 무거운 집계를 본문에서 2번 이상 재사용하거나, 옵티마이저가 조인·필터 순서를 잘못 꼬지 않게 차단할 때만
--        명시적으로 `AS MATERIALIZED (...)`를 고려합니다.

-- A. FROM절 서브쿼리
-- 계획시간=0.132ms, 실행시간=0.156ms (총 시간=0.288ms) → 조건 푸시다운으로 인덱스 스캔 수행
EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM (
    SELECT order_id, customer_id, amount
    FROM orders_perf
) AS s
WHERE customer_id = 42;

-- B. 일반 CTE
-- 계획시간=0.086ms, 실행시간=0.175ms (총 시간=0.261ms) → CTE 인라이닝(PG 12+)으로 A와 동일하게 인덱스 스캔 수행
EXPLAIN (ANALYZE, BUFFERS)
WITH s AS (
    SELECT order_id, customer_id, amount
    FROM orders_perf
)
SELECT *
FROM s
WHERE customer_id = 42;

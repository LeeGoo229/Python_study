/*
================================================================================
[SQL_Window_Explain_Comprehensive.sql]
DS Lv2 쿼리 최적화 전 범위 통합 실습 (Lv2.SQL최적화.sql 전체 + 교재 p.1~50 + 종합 실습) —
  1. 실습데이터 구조 확인 (query_lab 스키마 · 4개 테이블 · PK/FK/CHECK · 무결성 점검 · 기준 뷰)
  2. 실행계획 기초 (EXPLAIN vs EXPLAIN (ANALYZE, BUFFERS))
  3. 복수 테이블 결합과 데이터 정확성 (4테이블 INNER JOIN · Granularity · 재조인 함정 · LEFT JOIN 필터 위치)
  4. 중첩 서브쿼리와 CTE · 중간결과테이블 4종 비교 (Subquery · CTE · VIEW · TEMP TABLE)
  5. 윈도우 함수 실습 (GROUP BY vs OVER · 순위 · Top-N · 비율 · 누적합 · LAG · 이동평균 · 탐색/등급)
  6. 실행계획 기반 비교 (10만 행 orders_perf · 인덱스 전후 · Subquery vs 일반 CTE vs MATERIALIZED CTE)
  7. [종합 실습] - 고객별 구매 현황과 매출 순위 (참고 코드 구현 · 함정 검증 · 다단계 CTE · 확장 리포트)

▶ 참고 자료
- 교재: [2-3] DS.Lv2.쿼리최적화.pdf (전체 p.1 ~ p.50)
- 실습 원본: Lv2.SQL최적화.sql / 2026-12-08 Select Join Aggregation Practice [종합 실습] 참고 코드

▶ pgAdmin Query Tool 실행 안내
- `SET search_path TO query_lab;` 는 현재 열려 있는 Query Tool 세션에만 유지됩니다.
  새 탭에서 실행하거나 연결이 재시작되었다면 `SET search_path TO query_lab;` 를 먼저 실행하세요.
- 본 스크립트는 `IF NOT EXISTS`, `ON CONFLICT DO NOTHING`, `CREATE OR REPLACE VIEW`,
  `DROP TABLE IF EXISTS pg_temp.*`, `DROP INDEX IF EXISTS` 를 적용해 처음부터 끝까지 안전하게 재실행할 수 있습니다.
- `EXPLAIN (ANALYZE, BUFFERS)` 는 쿼리를 실제로 끝까지 실행하므로,
  향후 INSERT/UPDATE/DELETE 실측 시에는 반드시 `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;` 으로 감싸세요.
================================================================================
*/


-- ============================================================================
-- 1. 실습데이터 구조 확인 (query_lab 스키마 · 테이블 · 제약조건 · 데이터 무결성)
-- ============================================================================

-- 1-1. 전용 스키마 생성 및 현재 세션 기본 경로 지정
CREATE SCHEMA IF NOT EXISTS query_lab;
SET search_path TO query_lab;

-- 1-2. 4개 핵심 테이블 DDL (1:N 관계 및 비즈니스 규칙 제약조건 확인)
/*
[비즈니스 도메인 & 테이블 관계 요약 — 온라인 교육 서비스 주문 데이터]
  - 금액 단위: 천 원 (할인 · 세금 · 환불 미고려)
  - customers (1) ──< orders (N) ──< order_items (N) >── products (1)
  - 행 단위(Granularity):
      * customers   : 고객 1명 = 1행 (PK: customer_id)
      * products    : 강의 상품 1개 = 1행 (PK: product_id)
      * orders      : 주문 1건 = 1행 (PK: order_id, FK: customer_id)
      * order_items : 한 주문 내 상품 1종류 = 1행 (복합 PK: (order_id, product_id))
  - 핵심 지표 규칙:
      * 매출        = 완료('completed') 주문의 SUM(quantity * unit_price)
      * 취소 주문   = 'cancelled' 상태는 매출 집계에서 제외
      * 평균 주문금액 = 완료 주문 총매출 ÷ 완료 주문 건수 (미구매 고객은 NULL)
*/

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
    -- CHECK 제약조건: 'completed' 또는 'cancelled' 이외의 상태값 입력 차단
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id   INTEGER        REFERENCES orders(order_id),
    product_id INTEGER        REFERENCES products(product_id),
    quantity   INTEGER        NOT NULL CHECK (quantity > 0),      -- 주문 수량 1개 이상
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),   -- 구매 당시 단가 0 이상
    PRIMARY KEY (order_id, product_id)                            -- 한 주문 내 동일 상품 중복 행 방지
);

-- 1-3. 기초 데이터 적재 (재실행 안전성 보장: ON CONFLICT DO NOTHING) & 기본 조회
INSERT INTO customers (customer_id, customer_name, region)
VALUES
    (1, '민수', '서울'),
    (2, '서연', '서울'),
    (3, '지훈', '부산'),
    (4, '유진', '부산')   -- ※ 미구매 고객 (LEFT JOIN & COUNT(col) vs COUNT(*) 검증 핵심 대상)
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
    (7, 3, DATE '2026-03-25', 'cancelled')  -- ※ 취소 주문 (매출 900.00 상당, 집계 시 반드시 제외)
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
    (7, 103, 9, 100)   -- ※ 취소 주문 7번의 상세 (완료 매출 700.00 과 섞이면 안 됨)
ON CONFLICT (order_id, product_id) DO NOTHING;

SELECT * FROM customers   ORDER BY customer_id ASC;
SELECT * FROM products    ORDER BY product_id ASC;
SELECT * FROM orders      ORDER BY order_id ASC;
SELECT * FROM order_items ORDER BY order_id ASC, product_id ASC;

-- 1-4. 데이터 구조 및 무결성 점검 쿼리
-- (a) 4개 테이블별 총 행 수 요약 (예상: customers=4, products=3, orders=7, order_items=9)
SELECT 'customers'   AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL
SELECT 'products'    AS table_name, COUNT(*) AS row_count FROM products
UNION ALL
SELECT 'orders'      AS table_name, COUNT(*) AS row_count FROM orders
UNION ALL
SELECT 'order_items' AS table_name, COUNT(*) AS row_count FROM order_items;

-- (b) PostgreSQL 카탈로그(information_schema)로 PK · FK · CHECK 제약조건 구조 확인
SELECT
    tc.table_name,
    tc.constraint_type,
    tc.constraint_name,
    STRING_AGG(kcu.column_name::text, ', ' ORDER BY kcu.ordinal_position) AS key_columns
FROM information_schema.table_constraints AS tc
LEFT JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_schema = kcu.constraint_schema
   AND tc.constraint_name   = kcu.constraint_name
   AND tc.table_name        = kcu.table_name
WHERE tc.table_schema = 'query_lab'
  AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY', 'CHECK')
GROUP BY
    tc.table_name,
    tc.constraint_type,
    tc.constraint_name
ORDER BY
    tc.table_name ASC,
    tc.constraint_type DESC,
    tc.constraint_name ASC;

-- (c) 주문 상태별 행 단위 검증 — 1:N JOIN 후 COUNT(*) vs COUNT(DISTINCT order_id) 비교
--     예상 결과:
--       cancelled : joined_item_rows=1, distinct_orders=1, sales_amount=900.00
--       completed : joined_item_rows=8, distinct_orders=6, sales_amount=700.00
SELECT
    o.status,
    COUNT(*)                       AS joined_item_rows,
    COUNT(DISTINCT o.order_id)     AS distinct_orders,
    SUM(i.quantity * i.unit_price) AS sales_amount
FROM orders AS o
JOIN order_items AS i
    ON o.order_id = i.order_id
GROUP BY o.status
ORDER BY o.status ASC;

-- (d) 미구매 고객(주문이 0건인 고객) 확인 — LEFT JOIN 이후 누락 방지 대상 식별
--     예상 결과: customer_id=4, customer_name='유진', region='부산'
SELECT
    c.customer_id,
    c.customer_name,
    c.region
FROM customers AS c
LEFT JOIN orders AS o
    ON c.customer_id = o.customer_id
WHERE o.order_id IS NULL
ORDER BY c.customer_id ASC;

-- 1-5. 분석용 기준 데이터 뷰(completed_order_sales) 생성 및 확인
--      주문 1건 = 1행 단위로 완료 주문 매출을 요약해 후속 결합·집계·윈도우·종합 실습에서 재사용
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

-- 예상: 완료 주문 6건 (order_id 1~6), order_sales 합계 700.00
SELECT
    order_id,
    customer_id,
    order_date,
    order_sales
FROM completed_order_sales
ORDER BY order_id ASC;


-- ============================================================================
-- 2. 실행계획 기초 (Lv2.SQL최적화.sql · [2-3] p.12 ~ p.14)
-- ============================================================================

-- 2-1. EXPLAIN: 쿼리를 실제 실행하지 않고 옵티마이저의 "예상 실행 계획(cost, rows)"만 확인
EXPLAIN
SELECT *
FROM orders
WHERE customer_id = 1;

-- 2-2. EXPLAIN (ANALYZE, BUFFERS): 쿼리를 끝까지 실제 실행해 소요 시간(ms)·실제 행 수·버퍼 사용량 확인
--      ※ 7행 소규모 테이블에서는 인덱스를 타는 것보다 처음부터 순차 읽기(Seq Scan)가 더 빠르고 합리적임
EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM orders
WHERE customer_id = 1;


-- ============================================================================
-- 3. 복수 테이블 결합과 데이터 정확성 (Lv2.SQL최적화.sql · [2-3] p.15 ~ p.22)
-- ============================================================================

-- 3-1. 4개 테이블 INNER JOIN — 완료 주문에 대해 누가, 언제, 어떤 상품을, 얼마에 구매했는지 확인
--      예상 결과: 8행 (주문 1·6에 상품 2개씩 포함, 한 행의 의미 = 주문 내 상품 1종류)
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

-- 3-2. JOIN 이후 COUNT(*)가 실제 완료 주문 건수와 다른 이유 (1:N 결합으로 행 단위 확장)
--      예상 결과: joined_rows=8, completed_orders=6, total_sales=700.00
SELECT
    COUNT(*)                       AS joined_rows,       -- 주문 상세 8행
    COUNT(DISTINCT o.order_id)     AS completed_orders,  -- 고유 완료 주문 6건
    SUM(i.quantity * i.unit_price) AS total_sales        -- 완료 매출 700.00
FROM orders AS o
JOIN order_items AS i
    ON o.order_id = i.order_id
WHERE o.status = 'completed';

-- 3-3. [잘못된 결합 함정] 이미 주문 단위로 집계된 VIEW(completed_order_sales)를 order_items와 재조인하면?
--      주문 1(100)·주문 6(100)이 상세 2행씩과 만나 두 번씩 더해져 700 → 900으로 부풀려짐
SELECT SUM(s.order_sales) AS wrong_total
FROM completed_order_sales AS s
JOIN order_items AS i
    ON s.order_id = i.order_id;

-- 3-4. [LEFT JOIN 필터 위치 비교] 모든 고객을 표시하고 2026년 3월 완료 주문이 있으면 주문 ID 함께 표시
-- (X) 잘못된 쿼리: 우측 테이블(o) 조건을 WHERE에 두면 NULL 행이 제거되어 3(지훈), 4(유진)가 탈락(2행만 반환)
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

-- (O) 올바른 쿼리: 연결할 우측 테이블 필터 조건을 ON 절 안에 배치 → 전체 4명 유지(1-5, 2-6, 3-NULL, 4-NULL)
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
-- 4. 중첩 서브쿼리와 CTE · 중간결과테이블 4종 비교 (Lv2.SQL최적화.sql · [2-3] p.23 ~ p.29)
-- ============================================================================
/*
[비즈니스 요구]
- 완료 주문('completed') 매출을 고객별로 합산하고, 누적 구매금액이 250 이상인 고객 찾기
- 4가지 방법(Subquery · CTE · VIEW · TEMP TABLE) 모두 동일한 2행 출력 검증:
    customer_id = 1 (민수) → 300.00
    customer_id = 2 (서연) → 300.00
*/

-- 4-1. [방법 1] 중첩 서브쿼리 (Nested Subquery — FROM절 파생 테이블)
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

-- 4-2. [방법 2] CTE (Common Table Expression — WITH 절로 단계별 이름 부여)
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

-- 4-3. [방법 3] VIEW 활용 (1-5에서 생성한 논리 기준 뷰 `completed_order_sales` 재사용)
SELECT
    customer_id,
    SUM(order_sales) AS total_sales
FROM completed_order_sales
GROUP BY customer_id
HAVING SUM(order_sales) >= 250
ORDER BY customer_id ASC;

-- 4-4. [방법 4] TEMP TABLE 활용 (현재 세션에 물리적 임시 테이블 생성 후 후속 조회)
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
-- 5. 윈도우 함수 실습 (Lv2.SQL최적화.sql · [2-3] p.30 ~ p.41)
-- ============================================================================

-- 5-1. 일반 집계(GROUP BY) vs 윈도우 함수(OVER (PARTITION BY ...)) 비교 (p.32)
-- (A) GROUP BY: 고객 3명 → 3행으로 축소 (개별 order_id 함께 표시 불가)
SELECT
    customer_id,
    SUM(order_sales) AS customer_sales
FROM completed_order_sales
GROUP BY customer_id
ORDER BY customer_id ASC;

-- (B) 윈도우 함수: 6건의 개별 주문 행을 그대로 유지하며 고객 총매출을 나란히 출력
SELECT
    order_id,
    customer_id,
    order_sales,
    SUM(order_sales) OVER (
        PARTITION BY customer_id
    ) AS customer_sales
FROM completed_order_sales
ORDER BY customer_id ASC, order_id ASC;

-- 5-2. OVER() 3요소 — PARTITION BY · ORDER BY · ROWS 프레임 구조 확인 (p.33)
--      고객별로 주문을 모으고(PARTITION BY), 날짜·주문ID 순으로 정렬해(ORDER BY),
--      첫 주문부터 현재 주문까지 누적합(ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)을 계산
--      ※ OVER 내부 ORDER BY는 계산 순서, 쿼리 맨 끝 ORDER BY는 최종 출력 정렬 순서
SELECT
    order_id,
    customer_id,
    order_date,
    order_sales,
    SUM(order_sales) OVER (
        PARTITION BY customer_id
        ORDER BY order_date ASC, order_id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS customer_running_sales
FROM completed_order_sales
ORDER BY customer_id ASC, order_date ASC, order_id ASC;

-- 5-3. 순위 함수 3종 비교 — ROW_NUMBER · RANK · DENSE_RANK (p.34)
--      예상 결과:
--        customer_id=1 (300) → row_no=1, sales_rank=1, dense_sales_rank=1
--        customer_id=2 (300) → row_no=2, sales_rank=1, dense_sales_rank=1
--        customer_id=3 (100) → row_no=3, sales_rank=3, dense_sales_rank=2
--      ※ RANK/DENSE_RANK의 ORDER BY에 customer_id를 넣으면 동점이 깨지므로 순위 기준 컬럼만 지정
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

-- 5-4. 윈도우 계산 결과로 Top-N 필터링 — 고객별 가장 최근 완료 주문 1건 조회 (p.35)
--      논리적 처리 순서상 WHERE가 윈도우 함수보다 먼저 실행되므로,
--      같은 SELECT 레벨의 WHERE에서는 `rn = 1`을 직접 필터링할 수 없음 → CTE/서브쿼리 필수
--      예상 결과: (1, order 5, 2026-03-05, 100), (2, order 6, 2026-03-20, 100), (3, order 4, 2026-02-20, 100)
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

-- 5-5. SUM OVER () — 전체 대비 고객별 매출 기여도(%) 계산 (p.36)
--      OVER () 안을 비우면 전체 행 합계(700.00)를 계산, NULLIF(..., 0)으로 0 나눗셈 오류 방지
--      예상 결과: 고객 1(42.86%), 고객 2(42.86%), 고객 3(14.29%)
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

-- 5-6. 누적합(Running Total) — 월별 매출과 누적 매출 (p.37)
--      예상 결과: 2026-01 (300 → 300), 2026-02 (200 → 500), 2026-03 (200 → 700)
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

-- 5-7. LAG — 전월 대비 매출 증감액 및 증감률(%) (p.38 ~ p.39)
-- (A) 기본 LAG 실습
--     예상 결과:
--       2026-01-01 | 300 | NULL | NULL | NULL
--       2026-02-01 | 200 | 300  | -100 | -33.33
--       2026-03-01 | 200 | 200  |    0 |   0.00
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

-- (B) [실무 보강] 누락 월 방지 패턴 (p.39 경고 대응)
--     LAG는 '달력상의 전달'이 아니라 '정렬 결과의 이전 행'을 읽으므로, 매출 0원 달이 빠지면
--     두 달 전 값을 전달로 착각함 → generate_series 연속 월 달력 LEFT JOIN + COALESCE(..., 0)
WITH month_calendar AS (
    SELECT cal.month_ts::date AS sales_month
    FROM generate_series(
        DATE '2026-01-01',
        DATE '2026-03-01',
        INTERVAL '1 month'
    ) AS cal(month_ts)
),
monthly_sales AS (
    SELECT
        DATE_TRUNC('month', order_date)::date AS sales_month,
        SUM(order_sales) AS monthly_sales
    FROM completed_order_sales
    GROUP BY DATE_TRUNC('month', order_date)::date
),
filled_monthly AS (
    SELECT
        mc.sales_month,
        COALESCE(ms.monthly_sales, 0) AS monthly_sales
    FROM month_calendar AS mc
    LEFT JOIN monthly_sales AS ms
        ON mc.sales_month = ms.sales_month
),
compared AS (
    SELECT
        sales_month,
        monthly_sales,
        LAG(monthly_sales) OVER (ORDER BY sales_month ASC) AS previous_sales
    FROM filled_monthly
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

-- 5-8. 이동평균(Moving Average) — 직전 1개월 + 현재 월 = 최근 2개월 이동평균 (p.40)
--      예상 결과: 2026-01 (300.00), 2026-02 (250.00), 2026-03 (200.00)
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

-- 5-9. [추가 탐색 · 비율 함수 보강] LEAD · FIRST_VALUE · LAST_VALUE · NTILE · PERCENT_RANK (p.31, p.41)
-- (A) 고객별 주문 흐름 탐색 (이전 주문 / 다음 주문 / 첫 주문금액 / 마지막 주문금액)
--     ※ LAST_VALUE는 ORDER BY 시 기본 프레임(UNBOUNDED PRECEDING ~ CURRENT ROW) 때문에
--        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING 을 명시해야 파티션 끝값을 얻음
SELECT
    customer_id,
    order_id,
    order_date,
    order_sales,
    LAG(order_date)  OVER (PARTITION BY customer_id ORDER BY order_date ASC, order_id ASC) AS prev_order_date,
    LEAD(order_date) OVER (PARTITION BY customer_id ORDER BY order_date ASC, order_id ASC) AS next_order_date,
    FIRST_VALUE(order_sales) OVER (
        PARTITION BY customer_id
        ORDER BY order_date ASC, order_id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS first_order_sales,
    LAST_VALUE(order_sales) OVER (
        PARTITION BY customer_id
        ORDER BY order_date ASC, order_id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS last_order_sales
FROM completed_order_sales
ORDER BY customer_id ASC, order_date ASC, order_id ASC;

-- (B) 등급(NTILE) & 백분위 순위(PERCENT_RANK) — 완료 매출 기준 고객 분위/백분위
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
    NTILE(2) OVER (ORDER BY total_sales DESC, customer_id ASC) AS sales_half_bucket,
    ROUND(PERCENT_RANK() OVER (ORDER BY total_sales ASC)::numeric, 2) AS sales_pct_rank
FROM customer_sales
ORDER BY total_sales DESC, customer_id ASC;


-- ============================================================================
-- 6. 실행계획 기반 비교 (Lv2.SQL최적화.sql · [2-3] p.42 ~ p.47 — 10만 행 orders_perf)
-- ============================================================================

-- 6-1. 실습용 10만 행 테이블 생성 및 대량 더미 데이터 적재 + 통계정보 갱신 (p.42)
CREATE TABLE IF NOT EXISTS orders_perf (
    order_id    INTEGER        PRIMARY KEY,
    customer_id INTEGER        NOT NULL,
    order_date  DATE           NOT NULL,
    amount      NUMERIC(12, 2) NOT NULL
);

INSERT INTO orders_perf (order_id, customer_id, order_date, amount)
SELECT
    g,
    (g % 1000) + 1,                    -- customer_id 1~1000 균등 분포 (고객당 100행)
    DATE '2026-01-01' + (g % 365),
    ((g % 100) + 1) * 10
FROM generate_series(1, 100000) AS s(g)
ON CONFLICT (order_id) DO NOTHING;

ANALYZE orders_perf;

-- 6-2. [인덱스 생성 전] customer_id = 42 (100행) 조회 → Seq Scan(10만 행 전체 읽기) (p.43 ~ p.44)
DROP INDEX IF EXISTS idx_orders_perf_customer;
ANALYZE orders_perf;

/*
[참고 수치 비교 — 인덱스 생성 전]
- 교재 기준 예시: Seq Scan, cost 0.00..1887.00, Rows Removed by Filter: 99900,
                  Buffers shared hit=637, 실행 시간 4.640 ms
- pgAdmin 실측 예: Planning 0.891 ms / Execution 3.699 ms (합계 4.590 ms),
                  Seq Scan + Rows Removed by Filter: 99900
*/
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, customer_id, amount
FROM orders_perf
WHERE customer_id = 42;

-- 6-3. [인덱스 생성 후] B-Tree 인덱스 생성 + ANALYZE 통계정보 갱신 후 재측정 (p.43 ~ p.44)
CREATE INDEX IF NOT EXISTS idx_orders_perf_customer
ON orders_perf(customer_id);

ANALYZE orders_perf;

/*
[참고 수치 비교 — 인덱스 생성 후 (idx_orders_perf_customer)]
- 교재 기준 예시: Bitmap Index Scan + Bitmap Heap Scan, cost 5.07..271.71,
                  Index Cond로 100행 직접 추출(Rows Removed by Filter 없음),
                  Buffers hit=100 + read=2 (총 102블록), 실행 시간 1.268 ms (약 73% 단축)
- pgAdmin 실측 예: Planning 1.572 ms / Execution 0.166 ms (합계 1.738 ms),
                  Index Cond로 100행 직접 추출(필터 제거 0행)
                  ※ 직후 첫 쿼리 Planning이 다소 높은 것은 인덱스·통계 카탈로그 최초 캐시 적재 영향
*/
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, customer_id, amount
FROM orders_perf
WHERE customer_id = 42;

-- 6-4. 인덱스가 있는 상태에서 Subquery vs 일반 CTE vs MATERIALIZED CTE 비교 (p.46 ~ p.47)
-- A. FROM절 서브쿼리 → 조건 하향 추진(Predicate Pushdown)으로 인덱스 스캔 수행
--    pgAdmin 실측 예: Planning 0.132 ms / Execution 0.156 ms (합계 0.288 ms)
EXPLAIN (ANALYZE, BUFFERS)
SELECT *
FROM (
    SELECT order_id, customer_id, amount
    FROM orders_perf
) AS s
WHERE customer_id = 42;

-- B. 일반 CTE → PostgreSQL 12+ CTE 인라이닝(Inlining)으로 서브쿼리와 동일하게 인덱스 스캔 수행
--    pgAdmin 실측 예: Planning 0.086 ms / Execution 0.175 ms (합계 0.261 ms)
--    실행계획 트리에 `CTE Scan on s` 노드가 사라지고 Bitmap/Index Scan이 직접 나타나면 인라이닝 성공
EXPLAIN (ANALYZE, BUFFERS)
WITH s AS (
    SELECT order_id, customer_id, amount
    FROM orders_perf
)
SELECT *
FROM s
WHERE customer_id = 42;

-- C. 강제 구체화 CTE (AS MATERIALIZED) — p.46 체크 포인트 검증용
--    CTE 내부 10만 행을 먼저 Seq Scan으로 메모리/임시영역에 생성(`CTE Scan on s`)한 뒤
--    바깥에서 WHERE customer_id = 42 를 평가해 `Rows Removed by Filter: 99900` 발생 확인
EXPLAIN (ANALYZE, BUFFERS)
WITH s AS MATERIALIZED (
    SELECT order_id, customer_id, amount
    FROM orders_perf
)
SELECT *
FROM s
WHERE customer_id = 42;

-- D. 비구체화 명시 CTE (AS NOT MATERIALIZED) — 참고용
--    여러 번 참조되는 CTE라도 바깥 조건 푸시다운을 강제하고 싶을 때 사용 (단, 반복 계산 여부 주의)
EXPLAIN (ANALYZE, BUFFERS)
WITH s AS NOT MATERIALIZED (
    SELECT order_id, customer_id, amount
    FROM orders_perf
)
SELECT *
FROM s
WHERE customer_id = 42;

/*
[교재 p.47 — 실행계획 비교 5대 측정 원칙]
1. 같은 데이터와 같은 조건으로 비교한다.
2. 두 쿼리의 실제 반환 결과가 동일한지(정확성) 먼저 확인한다.
3. 여러 번 반복 실행하여 버퍼 캐시(shared hit vs read)와 실행 순서의 영향을 고려한다.
4. 단 한 번의 미세한 시간 차이(예: 0.156 ms vs 0.175 ms)만으로 구조 우열을 단정하지 않는다.
5. 실행계획 트리의 노드별 `actual time`을 단순 합산하지 않는다 (상위 노드 시간에 하위 작업 시간 포함 가능).
*/


-- ============================================================================
-- 7. [종합 실습] - 고객별 구매 현황과 매출 순위 ([2-3] p.48 ~ p.49 · 참고 코드 기반)
-- ============================================================================
/*
[비즈니스 요구]
- 모든 고객(구매 이력이 없는 고객 포함)의 완료 주문 수, 누적 구매금액, 평균 주문금액, 전체 매출 순위 조회

[세부 조건 & SQL 유의 사항]
1. 취소 주문('cancelled') 제외 → 완료 주문 기준 `completed_order_sales` 사용
2. 고객 1명당 1행 출력 → `customers` 기준 `LEFT JOIN completed_order_sales` + `GROUP BY c.customer_id, c.customer_name`
3. 미구매 고객(4번 유진)의 주문 수는 0, 누적 구매금액은 0 → `COUNT(s.order_id)`, `COALESCE(SUM(s.order_sales), 0)`
4. 미구매 고객의 평균 주문금액은 NULL → `ROUND(AVG(s.order_sales), 2)` (COALESCE 미적용)
5. 같은 구매금액은 같은 순위, 다음 순위는 연속 번호, 미구매 고객도 순위 포함 → `DENSE_RANK() OVER (ORDER BY total_sales DESC)`

[예상 결과 (4행)]
  customer_id | customer_name | order_count | total_sales | avg_order_value | sales_rank
  ------------+---------------+-------------+-------------+-----------------+-----------
            1 | 민수          |           3 |      300.00 |          100.00 |          1
            2 | 서연          |           2 |      300.00 |          150.00 |          1
            3 | 지훈          |           1 |      100.00 |          100.00 |          2
            4 | 유진          |           0 |        0.00 |            NULL |          3

[비즈니스 해석 (p.49)]
- 민수(300)와 서연(300)은 누적 구매금액과 순위(공동 1위)가 같지만,
  민수는 구매 빈도(3회)가 높고 서연은 주문당 평균 구매금액(150.00)이 더 큽니다.
  → 총매출이 동일한 VIP 고객이라도 구매 패턴이 다르므로 세그먼트별 맞춤 전략(재구매 유지 vs 객단가 확대)이 필요합니다.
- 유진은 완료 주문이 0건이므로 평균 주문금액을 0이 아닌 NULL(계산 불가)로 유지해야 지표 왜곡이 없습니다.
*/

-- 7-1. [핵심 제출 쿼리] 참고 코드 기반 고객별 구매 현황 및 전체 매출 순위
WITH customer_summary AS (
    SELECT
        c.customer_id,
        c.customer_name,
        COUNT(s.order_id) AS order_count,
        COALESCE(SUM(s.order_sales), 0) AS total_sales,
        ROUND(AVG(s.order_sales), 2) AS avg_order_value
    FROM customers AS c
    LEFT JOIN completed_order_sales AS s
        ON c.customer_id = s.customer_id
    GROUP BY
        c.customer_id,
        c.customer_name
)
SELECT
    customer_id,
    customer_name,
    order_count,
    total_sales,
    avg_order_value,
    DENSE_RANK() OVER (
        ORDER BY total_sales DESC
    ) AS sales_rank
FROM customer_summary
ORDER BY sales_rank ASC, customer_id ASC;

-- 7-2. [함정 대조 검증] LEFT JOIN 후 COUNT(*) vs COUNT(s.order_id) 차이 확인
--      미구매 고객 4번 유진은 LEFT JOIN으로 NULL 행이 1줄 생성되므로
--      COUNT(*)는 1로 잘못 세고, NULL을 무시하는 COUNT(s.order_id)만 정확히 0을 반환함
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(*)          AS wrong_count_star,     -- (X) 유진 = 1
    COUNT(s.order_id) AS correct_order_count   -- (O) 유진 = 0
FROM customers AS c
LEFT JOIN completed_order_sales AS s
    ON c.customer_id = s.customer_id
GROUP BY
    c.customer_id,
    c.customer_name
ORDER BY c.customer_id ASC;

-- 7-3. [뷰 미사용 독립 쿼리] 원본 3개 테이블만으로 다단계 CTE 구성 (1:N 중복 집계 방지)
--      orders와 order_items를 먼저 주문 단위로 집계(order_summary)한 뒤 customers에 LEFT JOIN
WITH order_summary AS (
    SELECT
        o.order_id,
        o.customer_id,
        SUM(i.quantity * i.unit_price) AS order_sales
    FROM orders AS o
    JOIN order_items AS i
        ON o.order_id = i.order_id
    WHERE o.status = 'completed'
    GROUP BY
        o.order_id,
        o.customer_id
),
customer_summary AS (
    SELECT
        c.customer_id,
        c.customer_name,
        COUNT(os.order_id) AS order_count,
        COALESCE(SUM(os.order_sales), 0) AS total_sales,
        ROUND(AVG(os.order_sales), 2) AS avg_order_value
    FROM customers AS c
    LEFT JOIN order_summary AS os
        ON c.customer_id = os.customer_id
    GROUP BY
        c.customer_id,
        c.customer_name
)
SELECT
    customer_id,
    customer_name,
    order_count,
    total_sales,
    avg_order_value,
    DENSE_RANK() OVER (
        ORDER BY total_sales DESC
    ) AS sales_rank
FROM customer_summary
ORDER BY sales_rank ASC, customer_id ASC;

-- 7-4. [확장 리포트] 지역 · 매출 비중(%) · 순위 함수 3종 통합 고객 분석
WITH customer_summary AS (
    SELECT
        c.customer_id,
        c.customer_name,
        c.region,
        COUNT(s.order_id) AS order_count,
        COALESCE(SUM(s.order_sales), 0) AS total_sales,
        ROUND(AVG(s.order_sales), 2) AS avg_order_value
    FROM customers AS c
    LEFT JOIN completed_order_sales AS s
        ON c.customer_id = s.customer_id
    GROUP BY
        c.customer_id,
        c.customer_name,
        c.region
)
SELECT
    customer_id,
    customer_name,
    region,
    order_count,
    total_sales,
    avg_order_value,
    ROUND(
        100.0 * total_sales / NULLIF(SUM(total_sales) OVER (), 0),
        2
    ) AS sales_share_pct,
    ROW_NUMBER() OVER (ORDER BY total_sales DESC, customer_id ASC) AS row_no,
    RANK()       OVER (ORDER BY total_sales DESC)                  AS rank_with_gap,
    DENSE_RANK() OVER (ORDER BY total_sales DESC)                  AS dense_sales_rank
FROM customer_summary
ORDER BY dense_sales_rank ASC, customer_id ASC;

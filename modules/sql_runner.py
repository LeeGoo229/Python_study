"""
sql_runner.py
추후 SQL 학습 확장을 위한 인메모리 SQL 엔진 (DuckDB / SQLite 지원)
기본 분석용 테이블(고객, 주문, 상품)을 자동 탑재하여
웹에서 실시간 쿼리 실행 및 결과 표(DataFrame)를 반환합니다.
"""

import traceback
from typing import Dict, Any, List, Optional
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    pd = None

try:
    import duckdb
    HAS_DUCKDB = True
except ImportError:
    HAS_DUCKDB = False
    duckdb = None
import sqlite3

class SQLEngine:
    def __init__(self, backend: Optional[str] = None):
        self.conn = None
        if backend == "sqlite":
            self.backend = "sqlite"
        elif backend == "duckdb":
            if not HAS_DUCKDB:
                raise RuntimeError("duckdb is not installed")
            self.backend = "duckdb"
        else:
            self.backend = "duckdb" if HAS_DUCKDB else "sqlite"
        self._init_database()
        
    def _init_database(self):
        """인메모리 DB 연결 및 분석용 예제 테이블 생성"""
        if self.backend == "duckdb":
            self.conn = duckdb.connect(database=":memory:")
            self._seed_sample_data_duckdb()
        else:
            self.conn = sqlite3.connect(":memory:")
            self._seed_sample_data_sqlite()
            
    def _seed_sample_data_duckdb(self):
        # 1. 고객 테이블 (customers)
        self.conn.execute("""
            CREATE TABLE customers (
                customer_id INT PRIMARY KEY,
                name VARCHAR,
                gender VARCHAR,
                age INT,
                city VARCHAR,
                grade VARCHAR,
                join_date DATE
            );
            INSERT INTO customers VALUES
            (1, '김철수', 'M', 28, 'Seoul', 'Gold', '2023-01-15'),
            (2, '이영희', 'F', 34, 'Busan', 'Platinum', '2022-11-20'),
            (3, '박민수', 'M', 45, 'Seoul', 'Silver', '2023-03-01'),
            (4, '최지은', 'F', 23, 'Incheon', 'Bronze', '2023-05-12'),
            (5, '정현우', 'M', 31, 'Daegu', 'Gold', '2022-08-30'),
            (6, '강서연', 'F', 29, 'Seoul', 'Silver', '2023-02-14'),
            (7, '조상원', 'M', 52, 'Busan', 'Platinum', '2021-09-05'),
            (8, '윤하은', 'F', 38, 'Seoul', 'Gold', '2022-12-01');
        """)
        
        # 2. 상품 테이블 (products)
        self.conn.execute("""
            CREATE TABLE products (
                product_id INT PRIMARY KEY,
                product_name VARCHAR,
                category VARCHAR,
                price INT,
                stock INT
            );
            INSERT INTO products VALUES
            (101, '무선 마우스', 'Electronics', 25000, 150),
            (102, '기계식 키보드', 'Electronics', 89000, 80),
            (103, '커피 원두 1kg', 'Food', 22000, 300),
            (104, '텀블러', 'Living', 18000, 200),
            (105, '게이밍 모니터 27인치', 'Electronics', 350000, 45),
            (106, '유기농 녹차', 'Food', 15000, 120),
            (107, '노트북 거치대', 'Living', 32000, 90);
        """)
        
        # 3. 주문 테이블 (orders)
        self.conn.execute("""
            CREATE TABLE orders (
                order_id INT PRIMARY KEY,
                customer_id INT,
                product_id INT,
                quantity INT,
                order_date DATE,
                status VARCHAR
            );
            INSERT INTO orders VALUES
            (1001, 1, 101, 2, '2023-06-01', 'COMPLETED'),
            (1002, 2, 105, 1, '2023-06-02', 'COMPLETED'),
            (1003, 1, 103, 3, '2023-06-05', 'COMPLETED'),
            (1004, 3, 102, 1, '2023-06-08', 'CANCELLED'),
            (1005, 4, 104, 2, '2023-06-10', 'COMPLETED'),
            (1006, 5, 101, 1, '2023-06-12', 'COMPLETED'),
            (1007, 2, 102, 1, '2023-06-15', 'COMPLETED'),
            (1008, 6, 106, 4, '2023-06-18', 'COMPLETED'),
            (1009, 7, 105, 2, '2023-06-20', 'COMPLETED'),
            (1010, 8, 107, 1, '2023-06-22', 'COMPLETED'),
            (1011, 1, 104, 1, '2023-06-25', 'COMPLETED'),
            (1012, 5, 103, 2, '2023-06-28', 'COMPLETED');
        """)

    def _seed_sample_data_sqlite(self):
        cur = self.conn.cursor()
        cur.executescript("""
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                name TEXT, gender TEXT, age INTEGER, city TEXT, grade TEXT, join_date TEXT
            );
            INSERT INTO customers VALUES
            (1, '김철수', 'M', 28, 'Seoul', 'Gold', '2023-01-15'),
            (2, '이영희', 'F', 34, 'Busan', 'Platinum', '2022-11-20'),
            (3, '박민수', 'M', 45, 'Seoul', 'Silver', '2023-03-01'),
            (4, '최지은', 'F', 23, 'Incheon', 'Bronze', '2023-05-12'),
            (5, '정현우', 'M', 31, 'Daegu', 'Gold', '2022-08-30'),
            (6, '강서연', 'F', 29, 'Seoul', 'Silver', '2023-02-14'),
            (7, '조상원', 'M', 52, 'Busan', 'Platinum', '2021-09-05'),
            (8, '윤하은', 'F', 38, 'Seoul', 'Gold', '2022-12-01');
            
            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY,
                product_name TEXT, category TEXT, price INTEGER, stock INTEGER
            );
            INSERT INTO products VALUES
            (101, '무선 마우스', 'Electronics', 25000, 150),
            (102, '기계식 키보드', 'Electronics', 89000, 80),
            (103, '커피 원두 1kg', 'Food', 22000, 300),
            (104, '텀블러', 'Living', 18000, 200),
            (105, '게이밍 모니터 27인치', 'Electronics', 350000, 45),
            (106, '유기농 녹차', 'Food', 15000, 120),
            (107, '노트북 거치대', 'Living', 32000, 90);
            
            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER, product_id INTEGER, quantity INTEGER, order_date TEXT, status TEXT
            );
            INSERT INTO orders VALUES
            (1001, 1, 101, 2, '2023-06-01', 'COMPLETED'),
            (1002, 2, 105, 1, '2023-06-02', 'COMPLETED'),
            (1003, 1, 103, 3, '2023-06-05', 'COMPLETED'),
            (1004, 3, 102, 1, '2023-06-08', 'CANCELLED'),
            (1005, 4, 104, 2, '2023-06-10', 'COMPLETED'),
            (1006, 5, 101, 1, '2023-06-12', 'COMPLETED'),
            (1007, 2, 102, 1, '2023-06-15', 'COMPLETED'),
            (1008, 6, 106, 4, '2023-06-18', 'COMPLETED'),
            (1009, 7, 105, 2, '2023-06-20', 'COMPLETED'),
            (1010, 8, 107, 1, '2023-06-22', 'COMPLETED'),
            (1011, 1, 104, 1, '2023-06-25', 'COMPLETED'),
            (1012, 5, 103, 2, '2023-06-28', 'COMPLETED');
        """)
        self.conn.commit()

    def run_query(self, query: str) -> Dict[str, Any]:
        """SQL 쿼리를 실행하고 pandas DataFrame 및 통계를 반환"""
        clean_query = query.strip()
        if not clean_query:
            return {"success": False, "df": None, "error": "쿼리가 비어 있습니다.", "row_count": 0}
            
        try:
            if self.backend == "duckdb":
                df = self.conn.execute(clean_query).fetchdf()
            elif HAS_PANDAS and pd:
                df = pd.read_sql_query(clean_query, self.conn)
            else:
                cursor = self.conn.cursor()
                cursor.execute(clean_query)
                cols = [desc[0] for desc in cursor.description] if cursor.description else []
                rows = cursor.fetchall()
                df = [dict(zip(cols, r)) for r in rows]
                
            return {
                "success": True,
                "df": df,
                "error": None,
                "row_count": len(df)
            }
        except Exception as e:
            return {
                "success": False,
                "df": None,
                "error": str(e),
                "row_count": 0
            }

# SQL 실습용 샘플 커리큘럼 프리셋
SQL_CURRICULUM = [
    {
        "id": "sql_1",
        "title": "SQL 1. 기초 데이터 조회 (SELECT & WHERE)",
        "desc": """
### [문제 1] 서울에 거주하는 Gold 등급 이상의 고객 조회
고객(`customers`) 테이블에서 서울(`city = 'Seoul'`)에 거주하며 등급이 `'Gold'` 또는 `'Platinum'`인 고객의 `customer_id`, `name`, `grade`, `age`를 조회하세요.
""",
        "starter": "-- 여기에 SQL 쿼리를 작성하세요\nSELECT customer_id, name, grade, age\nFROM customers\nWHERE ",
        "solution": "SELECT customer_id, name, grade, age\nFROM customers\nWHERE city = 'Seoul' AND grade IN ('Gold', 'Platinum');",
        "explanation": "WHERE 절의 AND 연산자와 IN ('Gold', 'Platinum')을 사용하여 다중 조건을 필터링합니다."
    },
    {
        "id": "sql_2",
        "title": "SQL 2. 데이터 결합 (INNER JOIN)",
        "desc": """
### [문제 2] 주문별 고객명과 상품명, 결제금액 계산
주문(`orders`), 고객(`customers`), 상품(`products`) 테이블을 JOIN하여,
완료된 주문(`status = 'COMPLETED'`)에 대해 `order_id`, 고객명(`name`), 상품명(`product_name`), 수량(`quantity`), 총금액(`quantity * price AS total_price`)을 조회하세요.
""",
        "starter": "SELECT o.order_id, c.name, p.product_name, o.quantity, (o.quantity * p.price) AS total_price\nFROM orders o\nJOIN customers c ON o.customer_id = c.customer_id\nJOIN products p ON o.product_id = p.product_id\nWHERE ",
        "solution": "SELECT o.order_id, c.name, p.product_name, o.quantity, (o.quantity * p.price) AS total_price\nFROM orders o\nJOIN customers c ON o.customer_id = c.customer_id\nJOIN products p ON o.product_id = p.product_id\nWHERE o.status = 'COMPLETED'\nORDER BY o.order_id;",
        "explanation": "주문-고객, 주문-상품 간의 다대일(N:1) 관계를 INNER JOIN으로 결합하고 계산 열을 생성합니다."
    },
    {
        "id": "sql_3",
        "title": "SQL 3. 그룹별 집계 (GROUP BY & HAVING)",
        "desc": """
### [문제 3] 카테고리별 총 판매 수량 및 매출 합계
주문과 상품을 조인하여, 완료된 주문을 기준으로 카테고리(`category`)별 주문 건수(`order_count`), 총 판매수량(`total_qty`), 총 매출액(`total_revenue`)을 계산하고 총 매출액 내림차순으로 정렬하세요.
""",
        "starter": "SELECT p.category,\n       COUNT(o.order_id) AS order_count,\n       SUM(o.quantity) AS total_qty,\n       SUM(o.quantity * p.price) AS total_revenue\nFROM orders o\nJOIN products p ON o.product_id = p.product_id\nWHERE o.status = 'COMPLETED'\nGROUP BY ",
        "solution": "SELECT p.category,\n       COUNT(o.order_id) AS order_count,\n       SUM(o.quantity) AS total_qty,\n       SUM(o.quantity * p.price) AS total_revenue\nFROM orders o\nJOIN products p ON o.product_id = p.product_id\nWHERE o.status = 'COMPLETED'\nGROUP BY p.category\nORDER BY total_revenue DESC;",
        "explanation": "GROUP BY p.category로 묶고 집계 함수(COUNT, SUM)를 적용한 뒤 ORDER BY DESC로 정렬합니다."
    },
    {
        "id": "sql_4",
        "title": "SQL 4. [Lv2] CTE(WITH 절)와 LEFT JOIN (미구매 고객 포함 매출 집계)",
        "desc": """
### [문제 4] CTE로 완료 주문 매출 집계 후 미구매 고객 포함 조회
`WITH` 절(`completed_orders`)에 완료(`status = 'COMPLETED'`) 주문의 고객별 주문 건수와 총 매출액을 먼저 집계한 뒤,
`customers` 테이블을 기준으로 `LEFT JOIN`하여 주문 이력이 없는 고객('박민수' 등)도 `COALESCE(..., 0)`으로 포함해 조회하세요.
""",
        "starter": "WITH completed_orders AS (\n    SELECT o.customer_id,\n           COUNT(o.order_id) AS order_count,\n           SUM(o.quantity * p.price) AS total_spent\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY o.customer_id\n)\nSELECT c.customer_id, c.name, c.grade,\n       -- COALESCE로 NULL을 0으로 치환하세요\nFROM customers c\nLEFT JOIN completed_orders co ON c.customer_id = co.customer_id\nORDER BY total_spent DESC, c.customer_id;",
        "solution": "WITH completed_orders AS (\n    SELECT o.customer_id,\n           COUNT(o.order_id) AS order_count,\n           SUM(o.quantity * p.price) AS total_spent\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY o.customer_id\n)\nSELECT c.customer_id, c.name, c.grade,\n       COALESCE(co.order_count, 0) AS order_count,\n       COALESCE(co.total_spent, 0) AS total_spent\nFROM customers c\nLEFT JOIN completed_orders co ON c.customer_id = co.customer_id\nORDER BY total_spent DESC, c.customer_id;",
        "explanation": "완료 주문 필터(WHERE status = 'COMPLETED')를 CTE 내부에서 먼저 처리한 뒤 LEFT JOIN하면 미구매·취소 고객 행이 누락되지 않습니다."
    },
    {
        "id": "sql_5",
        "title": "SQL 5. [Lv2] 윈도우 함수 순위 (RANK · DENSE_RANK OVER)",
        "desc": """
### [문제 5] 고객별 완료 주문 총매출과 매출 순위 계산
완료(`status = 'COMPLETED'`) 주문 기준 고객별 총매출(`total_spent`)을 구하고,
윈도우 함수 `RANK() OVER (ORDER BY total_spent DESC)`와 `DENSE_RANK() OVER (ORDER BY total_spent DESC)`로 순위를 함께 출력하세요.
""",
        "starter": "WITH customer_sales AS (\n    SELECT c.customer_id, c.name, c.city,\n           SUM(o.quantity * p.price) AS total_spent\n    FROM orders o\n    JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY c.customer_id, c.name, c.city\n)\nSELECT customer_id, name, city, total_spent,\n       -- RANK() 및 DENSE_RANK() 윈도우 함수를 작성하세요\nFROM customer_sales\nORDER BY sales_rank, customer_id;",
        "solution": "WITH customer_sales AS (\n    SELECT c.customer_id, c.name, c.city,\n           SUM(o.quantity * p.price) AS total_spent\n    FROM orders o\n    JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY c.customer_id, c.name, c.city\n)\nSELECT customer_id, name, city, total_spent,\n       RANK() OVER (ORDER BY total_spent DESC) AS sales_rank,\n       DENSE_RANK() OVER (ORDER BY total_spent DESC) AS dense_rank\nFROM customer_sales\nORDER BY sales_rank, customer_id;",
        "explanation": "GROUP BY로 고객별 집계를 마친 CTE 결과에 OVER (ORDER BY ...) 윈도우 함수를 적용하면 행을 축소하지 않고 순위를 계산할 수 있습니다."
    },
    {
        "id": "sql_6",
        "title": "SQL 6. [Lv2] 윈도우 함수 누적 매출 및 직전 주문 대비 변화 (SUM OVER · LAG)",
        "desc": """
### [문제 6] 완료 주문의 날짜순 누적 매출과 직전 주문 금액 비교
완료(`status = 'COMPLETED'`) 주문에 대해 주문 금액(`amount = o.quantity * p.price`)을 계산하고,
`order_date, order_id` 순으로 **누적 매출(`running_total`)**과 **직전 주문 금액(`prev_amount`)**을 `SUM(...) OVER` 및 `LAG(...) OVER`로 조회하세요.
""",
        "starter": "WITH order_amounts AS (\n    SELECT o.order_id, o.order_date,\n           (o.quantity * p.price) AS amount\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n)\nSELECT order_id, order_date, amount,\n       -- SUM(amount) OVER (...) AS running_total, LAG(amount) OVER (...) AS prev_amount\nFROM order_amounts\nORDER BY order_date, order_id;",
        "solution": "WITH order_amounts AS (\n    SELECT o.order_id, o.order_date,\n           (o.quantity * p.price) AS amount\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n)\nSELECT order_id, order_date, amount,\n       SUM(amount) OVER (ORDER BY order_date, order_id) AS running_total,\n       LAG(amount) OVER (ORDER BY order_date, order_id) AS prev_amount\nFROM order_amounts\nORDER BY order_date, order_id;",
        "explanation": "SUM(col) OVER (ORDER BY ...)는 정렬 순서에 따른 누적합을, LAG(col) OVER (ORDER BY ...)는 직전 행의 값을 반환합니다."
    },
    {
        "id": "sql_7",
        "title": "SQL 7. [Lv2] 다단계 CTE + Top-1 추출 (카테고리별 최고 매출 상품)",
        "desc": """
### [문제 7] 카테고리별 매출 1위 상품과 카테고리 내 매출 비중(%)
완료 주문 기준 상품별 매출 합계를 집계한 뒤,
`ROW_NUMBER() OVER (PARTITION BY category ORDER BY product_revenue DESC, product_id)`로 카테고리별 순위를 매기고,
`SUM(product_revenue) OVER (PARTITION BY category)`를 이용해 카테고리 내 매출 비중(`pct_in_category`)과 함께 **각 카테고리의 1위 상품(`rn = 1`)**만 조회하세요.
""",
        "starter": "WITH product_sales AS (\n    SELECT p.category, p.product_id, p.product_name,\n           SUM(o.quantity * p.price) AS product_revenue\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY p.category, p.product_id, p.product_name\n),\nranked AS (\n    SELECT category, product_id, product_name, product_revenue,\n           ROUND(100.0 * product_revenue / SUM(product_revenue) OVER (PARTITION BY category), 1) AS pct_in_category,\n           ROW_NUMBER() OVER (PARTITION BY category ORDER BY product_revenue DESC, product_id) AS rn\n    FROM product_sales\n)\nSELECT category, product_name, product_revenue, pct_in_category\nFROM ranked\nWHERE -- 1위 상품만 필터링하세요\nORDER BY product_revenue DESC;",
        "solution": "WITH product_sales AS (\n    SELECT p.category, p.product_id, p.product_name,\n           SUM(o.quantity * p.price) AS product_revenue\n    FROM orders o\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY p.category, p.product_id, p.product_name\n),\nranked AS (\n    SELECT category, product_id, product_name, product_revenue,\n           ROUND(100.0 * product_revenue / SUM(product_revenue) OVER (PARTITION BY category), 1) AS pct_in_category,\n           ROW_NUMBER() OVER (PARTITION BY category ORDER BY product_revenue DESC, product_id) AS rn\n    FROM product_sales\n)\nSELECT category, product_name, product_revenue, pct_in_category\nFROM ranked\nWHERE rn = 1\nORDER BY product_revenue DESC;",
        "explanation": "윈도우 함수 결과(rn)는 같은 SELECT의 WHERE 절에서 바로 필터링할 수 없으므로, 다단계 CTE(ranked)로 감싼 뒤 바깥 SELECT에서 WHERE rn = 1로 Top-N을 추출합니다."
    },
    {
        "id": "sql_8",
        "title": "SQL 8. [Lv2] 평균 초과 우수 거래 분석 (서브쿼리)",
        "desc": """
### [문제 8] 완료 주문 중 전체 평균 주문 금액을 초과한 거래 조회
완료 주문만 대상으로 금액을 계산한 후 같은 모집단의 평균을 구하세요. 평균을 초과한 주문의 번호, 상품명, 금액을 금액 내림차순으로 조회합니다.
""",
        "starter": "WITH completed_sales AS (\n    SELECT o.order_id, p.product_name, o.quantity * p.price AS amount\n    FROM orders o JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n)\nSELECT order_id, product_name, amount\nFROM completed_sales\nWHERE -- 평균 초과 조건 작성\nORDER BY amount DESC, order_id;",
        "solution": "WITH completed_sales AS (\n    SELECT o.order_id, p.product_name, o.quantity * p.price AS amount\n    FROM orders o JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n)\nSELECT order_id, product_name, amount\nFROM completed_sales\nWHERE amount > (SELECT AVG(amount) FROM completed_sales)\nORDER BY amount DESC, order_id;",
        "explanation": "평균 계산과 비교에 같은 완료 주문 집합을 사용해 취소 주문의 영향을 제외합니다."
    },
    {
        "id": "sql_9",
        "title": "SQL 9. [Lv2] 분석용 데이터셋 JOIN 정합성 검증",
        "desc": """
### [문제 9] 주문 원본과 고객·상품 결합 후 행 수 검증
완료 주문의 원본 행 수(`source_count`)와 고객·상품 JOIN 결과 행 수(`joined_count`), 중복 없는 주문 수(`distinct_orders`)를 한 행으로 조회하세요.
""",
        "starter": "WITH completed_orders AS (\n    SELECT * FROM orders WHERE status = 'COMPLETED'\n), joined_sales AS (\n    SELECT o.order_id FROM completed_orders o\n    JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n)\nSELECT -- 세 가지 건수를 계산하세요\nFROM joined_sales;",
        "solution": "WITH completed_orders AS (\n    SELECT * FROM orders WHERE status = 'COMPLETED'\n), joined_sales AS (\n    SELECT o.order_id FROM completed_orders o\n    JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n)\nSELECT (SELECT COUNT(*) FROM completed_orders) AS source_count,\n       COUNT(*) AS joined_count,\n       COUNT(DISTINCT order_id) AS distinct_orders\nFROM joined_sales;",
        "explanation": "세 건수가 일치하면 이 예제에서 JOIN으로 주문이 누락되거나 중복 증식하지 않았음을 확인할 수 있습니다."
    },
    {
        "id": "sql_10",
        "title": "SQL 10. [Lv2] 지역별 판매 상위 상품 분석 (DENSE_RANK)",
        "desc": """
### [문제 10] 도시별 매출 상위 상품 및 매출 비중
완료 주문만 사용하여 도시·상품별 매출을 집계하고 도시 내 `DENSE_RANK` 상위 2위까지 조회하세요. 도시 전체 매출 대비 상품 매출 비중(%)도 계산합니다. 동점이면 동일 순위의 상품을 모두 포함합니다.
""",
        "starter": "WITH sales AS (\n    SELECT c.city, p.product_id, p.product_name, SUM(o.quantity * p.price) AS revenue\n    FROM orders o JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY c.city, p.product_id, p.product_name\n), ranked AS (\n    SELECT *, -- 순위 및 비중을 계산하세요\n    FROM sales\n)\nSELECT * FROM ranked WHERE -- 상위 2위\nORDER BY city, sales_rank, product_id;",
        "solution": "WITH sales AS (\n    SELECT c.city, p.product_id, p.product_name, SUM(o.quantity * p.price) AS revenue\n    FROM orders o JOIN customers c ON o.customer_id = c.customer_id\n    JOIN products p ON o.product_id = p.product_id\n    WHERE o.status = 'COMPLETED'\n    GROUP BY c.city, p.product_id, p.product_name\n), ranked AS (\n    SELECT *, DENSE_RANK() OVER (PARTITION BY city ORDER BY revenue DESC) AS sales_rank,\n           ROUND(100.0 * revenue / NULLIF(SUM(revenue) OVER (PARTITION BY city), 0), 2) AS revenue_pct\n    FROM sales\n)\nSELECT * FROM ranked WHERE sales_rank <= 2\nORDER BY city, sales_rank, product_id;",
        "explanation": "도시 전체 상품 매출에 대해 비중과 순위를 먼저 계산한 뒤 상위 순위를 선택해야 정확한 분모가 유지됩니다."
    }
]

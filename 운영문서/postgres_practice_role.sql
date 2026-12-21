-- SQL 실습용 PostgreSQL 전용 역할/DB 프로비저닝 예시 (비밀번호·접속 정보는 포함하지 않음)
-- 슈퍼유저로 실행. 인증(auth) DB와 반드시 분리된 별도 DB를 사용한다.
-- 실습 앱(modules/postgres_runner.py)은 이 역할로 접속해 연결별 pg_temp 스키마에만 쓴다.

CREATE ROLE codestudy_practice
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS
    CONNECTION LIMIT 20;
-- 비밀번호는 별도로 설정한다: psql 에서 \password codestudy_practice  (파일·저장소에 남기지 않기)

CREATE DATABASE codestudy_practice_db OWNER postgres;

-- 연습 DB: PUBLIC 권한을 모두 걷고 CONNECT, TEMP만 부여
REVOKE ALL ON DATABASE codestudy_practice_db FROM PUBLIC;
GRANT CONNECT, TEMP ON DATABASE codestudy_practice_db TO codestudy_practice;

\connect codestudy_practice_db
REVOKE ALL ON SCHEMA public FROM PUBLIC;   -- public 스키마 사용·생성 불가 (임시 스키마만 사용)

-- 인증 DB 등 다른 DB: 역할 접근 차단 (PUBLIC 기본 CONNECT 권한 제거; 앱 역할에는 별도 부여 필요)
-- REVOKE CONNECT ON DATABASE <auth_db_name> FROM PUBLIC;
-- GRANT  CONNECT ON DATABASE <auth_db_name> TO <auth_app_role>;

-- 클러스터 기본 DB(postgres 등)도 PUBLIC 기본 CONNECT 가 열려 있다 (로컬 테스트 역할 검증에서 확인). 필요 없으면 차단:
-- REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;

-- 모든 학습자가 같은 역할을 공유하므로 서로의 세션에 영향을 주는 함수의 PUBLIC 실행 권한을 연습 DB에서 회수 (앱 입력 검사와 이중 방어)
REVOKE EXECUTE ON FUNCTION pg_terminate_backend(integer, bigint) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pg_cancel_backend(integer) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION pg_sleep(double precision) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION set_config(text, text, boolean) FROM PUBLIC;

-- 역할 수준 안전장치 (앱도 연결 옵션으로 같은 값을 설정함)
ALTER ROLE codestudy_practice SET statement_timeout = '5s';
ALTER ROLE codestudy_practice SET lock_timeout = '5s';
ALTER ROLE codestudy_practice SET idle_in_transaction_session_timeout = '60s';
ALTER ROLE codestudy_practice SET search_path = pg_temp, pg_catalog;
ALTER ROLE codestudy_practice SET temp_file_limit = '64MB';

-- 점검: 아래 결과에 codestudy_practice의 접근이 연습 DB의 CONNECT/TEMP 외에 없어야 한다.
-- SELECT datname, has_database_privilege('codestudy_practice', datname, 'CONNECT') FROM pg_database;
-- pg_hba.conf 에서는 이 역할을 연습 DB로만, 필요한 주소에서만 접속하게 제한한다.

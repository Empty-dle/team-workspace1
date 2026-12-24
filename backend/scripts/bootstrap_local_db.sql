-- 本地开发库初始化（幂等）。仅用于本机开发，不要在生产执行。
-- 账号密码仅为本地占位，生产凭据由部署运维通过环境变量注入。

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app') THEN
        CREATE ROLE app LOGIN PASSWORD 'app';
    END IF;
END
$$;

SELECT 'CREATE DATABASE appdb OWNER app'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'appdb')\gexec

GRANT ALL PRIVILEGES ON DATABASE appdb TO app;

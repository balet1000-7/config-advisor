-- Практикум PostgreSQL: объём БД, роли и права доступа
SELECT current_database() AS db, pg_size_pretty(pg_database_size(current_database())) AS size;
SELECT relname AS table_name, pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_catalog.pg_statio_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 4;
DROP ROLE IF EXISTS advisor_app; DROP ROLE IF EXISTS advisor_readonly;
CREATE ROLE advisor_readonly NOLOGIN;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO advisor_readonly;
CREATE ROLE advisor_app LOGIN PASSWORD 'change_me' IN ROLE advisor_readonly;
GRANT INSERT, UPDATE ON recommendations, commissioning_tasks TO advisor_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO advisor_app;
SELECT grantee, table_name, string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privileges
FROM information_schema.role_table_grants
WHERE grantee IN ('advisor_app','advisor_readonly') AND table_name IN ('recommendations','hw_configs')
GROUP BY grantee, table_name ORDER BY grantee, table_name;
SHOW password_encryption;

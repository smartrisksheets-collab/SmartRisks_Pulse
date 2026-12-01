-- 079 down: remove the owner loop tables. Owner request history is lost. Safe to rerun.
BEGIN;

DROP TABLE IF EXISTS owner_loop_settings;
DROP TABLE IF EXISTS owner_requests;

COMMIT;

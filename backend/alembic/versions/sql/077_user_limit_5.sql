-- 077: new workspaces default to a 5-user limit (was 25).
-- Workspaces still on the old 25 limit move to 5 (user confirmed none has more
-- than 5 active members). Custom limits set in the admin panel are kept. Safe to rerun.
BEGIN;

ALTER TABLE tenants ALTER COLUMN max_users SET DEFAULT 5;
UPDATE tenants SET max_users = 5 WHERE max_users = 25;

COMMIT;

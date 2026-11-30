-- 077 down: restores the 25-user default for new workspaces.
-- Workspaces on 5 go back to 25. Safe to run more than once.
BEGIN;

ALTER TABLE tenants ALTER COLUMN max_users SET DEFAULT 25;
UPDATE tenants SET max_users = 25 WHERE max_users = 5;

COMMIT;

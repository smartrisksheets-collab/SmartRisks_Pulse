-- 083 down: remove the bell's last seen time. Every recent answer shows as unread again. Safe to rerun.
BEGIN;

DROP INDEX IF EXISTS ix_owner_requests_responded;
ALTER TABLE notification_prefs DROP COLUMN IF EXISTS owner_answers_seen_at;

COMMIT;

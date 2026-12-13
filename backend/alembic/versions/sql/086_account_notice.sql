-- 086: Pulse use notice acceptance, one record per account (not per workspace).
-- notice_version     = the notice version the account last accepted, e.g. '1.0'. NULL = never accepted.
-- notice_accepted_at = server time of that acceptance (UTC).
-- notice_accepted_ua = the browser's user agent at that time, shown as "Chrome on Windows".
-- Existing accounts keep NULL, so they see the notice once at their next sign-in. Safe to rerun.
BEGIN;

ALTER TABLE accounts ADD COLUMN IF NOT EXISTS notice_version VARCHAR(16);
ALTER TABLE accounts ADD COLUMN IF NOT EXISTS notice_accepted_at TIMESTAMPTZ;
ALTER TABLE accounts ADD COLUMN IF NOT EXISTS notice_accepted_ua VARCHAR(512);

COMMIT;

-- 078: an email per Dept/Risk Owner, stored beside the owner names as
-- {"Owner name": "owner@example.com"}. Used by the owner response loop.
-- Backfill: each listed owner takes the email on their most recently updated
-- active risk, when that email looks valid. Emails already set are kept, so
-- this is safe to rerun. Expand only: nothing is dropped or renamed.
BEGIN;

ALTER TABLE lookups ADD COLUMN IF NOT EXISTS risk_owner_emails JSONB NOT NULL DEFAULT '{}'::jsonb;

UPDATE lookups l
SET risk_owner_emails = sub.found || l.risk_owner_emails
FROM (
    SELECT t.tenant_id, jsonb_object_agg(t.owner, t.email) AS found
    FROM (
        SELECT DISTINCT ON (r.tenant_id, r.owner)
               r.tenant_id, r.owner, lower(btrim(r.owner_email)) AS email
        FROM risks r
        JOIN lookups lk ON lk.tenant_id = r.tenant_id
        WHERE r.deleted_at IS NULL
          AND r.owner = ANY(lk.risk_owner)
          AND btrim(coalesce(r.owner_email, '')) ~* '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]+$'
        ORDER BY r.tenant_id, r.owner, r.updated_at DESC NULLS LAST
    ) t
    GROUP BY t.tenant_id
) sub
WHERE l.tenant_id = sub.tenant_id;

COMMIT;

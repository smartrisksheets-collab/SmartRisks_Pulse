-- 084: a short reference for public form submissions (EXT-YYYY-NNNN), shown in their emails.
-- Existing rows get one in date order per workspace, and the id counter is seeded so new
-- numbers follow on. Safe to rerun: only rows without a reference are filled.
BEGIN;

ALTER TABLE external_submissions ADD COLUMN IF NOT EXISTS reference VARCHAR(20);

WITH numbered AS (
    SELECT id,
           tenant_id,
           created_at,
           ROW_NUMBER() OVER (PARTITION BY tenant_id ORDER BY created_at, id)
             + COALESCE((SELECT MAX(CAST(SUBSTRING(e2.reference FROM '^EXT-[0-9]{4}-([0-9]+)$') AS INTEGER))
                         FROM external_submissions e2
                         WHERE e2.tenant_id = e.tenant_id AND e2.reference IS NOT NULL), 0) AS n
    FROM external_submissions e
    WHERE reference IS NULL
)
UPDATE external_submissions s
SET reference = 'EXT-' || TO_CHAR(COALESCE(numbered.created_at, now()), 'YYYY') || '-' || LPAD(numbered.n::text, 4, '0')
FROM numbered
WHERE s.id = numbered.id;

CREATE UNIQUE INDEX IF NOT EXISTS uq_external_submissions_tenant_reference
    ON external_submissions (tenant_id, reference);

INSERT INTO id_counters (tenant_id, scope, last_value)
SELECT tenant_id, 'external', MAX(CAST(SUBSTRING(reference FROM '^EXT-[0-9]{4}-([0-9]+)$') AS INTEGER))
FROM external_submissions
WHERE reference IS NOT NULL
GROUP BY tenant_id
ON CONFLICT (tenant_id, scope) DO UPDATE
    SET last_value = GREATEST(id_counters.last_value, EXCLUDED.last_value);

COMMIT;

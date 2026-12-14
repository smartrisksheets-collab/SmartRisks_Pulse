# SmartRisk V2 build checks

Every build step is checked against this list before a snippet or patch is handed over.
Each check is reported in chat as pass, fail or not applicable (NA), with the failing output for any fail.

How this file grows: every bug, review finding or near miss adds a check here in the same change,
with the date and the cause in one line (section L). A check is never deleted. If it stops applying,
mark it "retired" with the date and the reason.

Sources: project instructions, the decisions log, lessons from past sessions (section L), and for
section S the Cloudflare security audit skill (github.com/cloudflare/security-audit-skill, MIT licence,
read 2026-12-01). Section S adapts its method and vulnerability classes to this stack. It is not a copy.

---

## A. Before writing code

| ID | Check |
|----|-------|
| A1 | Fetch origin staging, state the latest commit, and confirm it matches the user's machine. |
| A2 | Read every file the change touches, in full for React pages, modals and tables. No claim about a file that was not read this session. |
| A3 | List the edge cases: empty and null values, missing records, duplicate submissions, tenant isolation, role and permission scoping, plan limits and ended plans, timezones and date boundaries, existing data that predates the change. |
| A4 | For a change over 2 files, a migration or a new endpoint: file status inventory first, and wait for confirmation. |
| A5 | Confirm the migration head with `alembic heads` on staging before numbering a migration. |
| A6 | Name the file causing an error and its role before proposing a fix. |
| A7 | Every gap named in an inventory is confirmed by reading the code path that handles it, not inferred from a grep. |

## B. Backend

| ID | Check |
|----|-------|
| B1 | Every route is under `/api/v1/` and answers the `{data, error, meta}` envelope, including errors (4xx and 5xx), 410 and 422. |
| B2 | Routes and services never call `db.begin()`. Writes use `db.add()` and `await db.flush()`. Scheduler jobs own their own session. |
| B3 | Every query on a tenant table filters by `tenant_id`, including lookups by id, token or hash. A test proves another tenant cannot read or change the row. |
| B4 | Permission checks run in the backend on every write and every list, not only in the UI. A test covers a user without the permission. |
| B5 | Derived values (scores, statuses, labels, "today") come from one backend function that every surface calls. |
| B6 | Python typing rules: native hints only, `Column[T]` reads wrapped in `str()`, no ORM column in a boolean test, UUIDs compared as strings. |
| B7 | Input limits: every free-text field has a max length in the schema, every list has a max size, every date has a sane range, money is Decimal with at most 2 places. |
| B8 | "Today" for a user-facing date rule is the workspace date (`services/clock.local_now`), and the page offers the same date as its minimum. |
| B9 | Bulk paths (import, backfill) never fire per-record side effects such as emails, unless that is the stated intent. |
| B10 | Queue and scheduler jobs: one bad row never blocks the queue (attempts counted on every failure, give up after a limit), re-check the record's current state just before acting, and are safe to run twice. |
| B11 | Unique constraints back every "only once" rule. Do not rely on a read-then-write check alone. |
| B12 | Rows read under a lock (`with_for_update`) for any single-use action (tokens, approvals). |
| B13 | Audit log row for every change made on someone's behalf, naming who and how (for example "Ada via owner link"). |
| B14 | New Settings tab, page route or "?" explainer gets a `help_registry` entry (`test_help_coverage` fails otherwise). |
| B15 | JSONB key order is not stable (Postgres sorts keys by length). Order output by a known list, never by the stored dict. |
| B16 | A later step of a request (a reminder, a retry) re-reads what may have changed since the first step: the plan, the record, its owner and the owner's current email. A paused state never closes a row for good. |
| B17 | A risk's reported rating (band, elevated count, High or Critical wording) comes from `risk_status.rated_band`: residual band when controls are applied, stored inherent band otherwise. Never read `Risk.level` or `Risk.is_elevated` directly on a report surface. |

## C. Migrations

| ID | Check |
|----|-------|
| C1 | Hand-written. SQL lives once in `alembic/versions/sql/NNN_name.sql` with `NNN_name_down.sql`, run through the helper, and pasted unchanged into Supabase. |
| C2 | Wrapped in `BEGIN; ... COMMIT;`, uses `IF NOT EXISTS` and `IF EXISTS`, and is safe to run once. Constraints added inside a `DO` block that checks `pg_constraint`. |
| C3 | New tables: `ENABLE ROW LEVEL SECURITY` and `REVOKE ALL ... FROM anon, authenticated`. |
| C4 | Sandbox: upgrade head, downgrade one, upgrade again, on a fresh database. Check the columns exist after each step. |
| C5 | Existing rows: new NOT NULL columns have a default or a backfill. Once real data exists, expand then contract. |
| C6 | `CREATE INDEX CONCURRENTLY` goes in its own file and step. |

## D. Tests

| ID | Check |
|----|-------|
| D1 | New behaviour has tests: happy path, each validation error, permission, tenant isolation, and the edge cases from A3. |
| D2 | A test that guards a fix must fail without the fix. Revert the fix once and watch it fail. |
| D3 | Run the new test file, then the full backend suite on a fresh database. Report the counts. |
| D4 | Tests never load real keys. Every outbound key is in the blank list of the test setup. |
| D5 | HTTP tests that get a 4xx wait for the fire-and-forget `api_error_log` write (`_drain_error_log_writes` fixture), or the session teardown hangs on a lock. |
| D6 | After `expire_all()` or `expire()`, never touch an expired ORM attribute outside an awaited query (MissingGreenlet). Re-read with `populate_existing` or `await session.refresh(obj)`. |
| D7 | If a run is killed, recreate the test database before the next run. Leftover rows cause false failures. |
| D8 | In a test module that uses the async `session` fixture, put plain (non-async) tests after the async ones. Placed first, they leave the shared event loop unset and every async teardown fails with "attached to a different loop". |
| D9 | Time-based rules (working days, 8 AM runs, reminders) are tested with an explicit `now` passed in, across a weekend and in a non-UTC workspace. Never depend on the real clock. |

## F. Frontend

| ID | Check |
|----|-------|
| F1 | `npm run lint` with no new errors or warnings, and `npm run build` (includes the TypeScript check). Run `npm ci` when package files change. |
| F2 | TypeScript rules: strict, no `any`, no runtime values under `import type`, `catch { }` when silenced, components at module scope, every destructured prop used. |
| F3 | `apiGet`/`apiPost` already unwrap the envelope. Public pages without sign-in use `fetch` with `VITE_API_BASE_URL` and read `data` and `error` themselves. |
| F4 | Constants, maps and config in `src/types/` or `src/utils/`, never in a component file. |
| F5 | Only classes that exist in `index.css`, or are added in the same change. No inline style for layout or anything dark mode changes. |
| F6 | No hard-coded text colour that dark mode does not override (for example `color: var(--navy)` on a card title is invisible in dark mode). |
| F7 | Every table pages at 10 rows (`usePaged` and `Pager`). |
| F8 | Teal buttons have white text. Brand colours only, no gradients except the Home greeting. |
| F9 | Pages and routes guarded the same way the backend checks permission and module. Sidebar entries hidden when the user cannot open them. |
| F10 | Loading, empty, error and success states all render, including 410, 422 and 429 answers on public pages. |
| F11 | Forms: labels tied to inputs (`htmlFor`), `maxLength` matching the backend limit, `min` on dates matching the backend rule, error shown with `role="alert"`. |
| F12 | Never ship mockup sample values. Every element maps to real backend data. |
| F13 | Text colour on cards and modals uses `var(--accent-text)` or `var(--text)`, never `var(--navy)` or `var(--accent)` (those stay dark navy in dark mode). |
| F14 | A save that fails says why wherever the user is: a toast, the error in the sticky or top banner beside its Save button, and the bad field marked, scrolled into view and focused. Never only a line at the bottom of the page. |
| F16 | After an action saves data the page already shows (AI generate, approve, edit), invalidate the queries that feed it, so reopening a panel never shows a stale cached copy. |
| F15 | A count shown in more than one place (bell, sidebar, Home) comes from one backend query, and every action that changes it (approve, reject, mark seen) refreshes all of them. |
| F17 | A request that gets no answer (offline, aborted) shows "Network error. Please check your connection and try again.", never axios's raw "Network Error" text. |
| F18 | A full page move (sign out, forced reload) never waits on a network call first and never leaves a blank screen: show feedback at once, and index.html shows a spinner until the app code runs. Test on throttled "Slow 3G" against a production build. |
| F19 | The main JS file stays under 200 KB gzipped (`dist/assets/index-*.js` after `npm run build`). Pages other than Home and sign-in load as their own files (React.lazy), and heavy libraries (xlsx) load only when used. Check the size after every build that adds an import. |
| F20 | A nav click gives feedback within 100 ms on Slow 3G: the active link and page spinner change at once (BrowserRouter useTransitions={false}), and a page already downloaded draws with no spinner flash. |
| F21 | Every loading state is visible on its own background in light and dark mode: use `PageLoader` (teal ring, "Loading page", slow and offline messages) or `.page-loader-ring`, never a white spinner on a light page. |
| F22 | A page with no data in a new workspace shows an `EmptyGuide` (what it is, why it matters, first actions by permission, Help link), with wording in `utils/emptyGuides.ts`. It shows only when the workspace truly has none (not when filters hide rows) and goes away once data exists. |
| F23 | Every popover or floating card stays fully on screen: it flips above its button when there is no room below, and scrolls inside if taller than the screen. Check with the trigger near the bottom edge and on a short phone screen. |

## G. Browser check (every new screen or email)

| ID | Check |
|----|-------|
| G1 | Playwright screenshots at desktop (1280 wide), phone (iPhone 13) and dark mode, for each new screen and each state (loading aside). |
| G2 | No horizontal page scroll at phone width (`scrollWidth - innerWidth == 0`). Wide tables scroll inside `.table-wrap`. |
| G3 | Drive the main path by clicking, not only by API calls, and confirm the result on screen. |
| G4 | Console has no errors other than the expected HTTP status lines. |
| G5 | Every new email rendered to HTML and screenshotted. |
| G6 | Look at each screenshot before handing over. Fix what is wrong, then shoot again. |
| G7 | Emails are built from `services/email_layout.py` parts: workspace emails pass the workspace name and logo, links come from `app_url()` (FRONTEND_URL), colours from request data go through `safe_colour()`. |

## H. Delivery

| ID | Check |
|----|-------|
| H1 | Changes across more than 2 files go in one `.patch` built against the staging commit, with a same-named `.md` notes file. |
| H2 | Patch built with `git diff <base> --binary` so deletions and new files are included. Verify it applies with `git apply --check` on a clean worktree of the base. |
| H3 | Line endings preserved. Many files are CRLF. Edit with `newline=''` in Python, and confirm the diff only shows intended lines (a whole-file diff means the endings changed). Keep a missing final newline missing. |
| H4 | Patch and notes files live outside the repository folder. A patch committed into the repo is removed in the next change. |
| H5 | Full-diff review pass before handing over: read every changed line once more against sections B, F and S, and list the findings in chat. |
| H6 | Tracking docs (`SMARTRISK_V2_BUILD.md`, `SMARTRISK_V2_DECISIONS.md`) updated in the same push. New decisions get an index line. |
| H7 | Every command given to the user is PowerShell, with one line on what it changes. |

## S. Security

Method (adapted from the Cloudflare skill): first map the trust boundaries the change adds or touches
(public link, signed-in user, other tenant, scheduler, email provider, browser). A finding needs a real
boundary that is crossed and a concrete result (data read, data changed, money, email sent, denial of
service). Fix confirmed gaps immediately with a migration and targeted code, never later.

| ID | Check |
|----|-------|
| S1 | **Access control.** Every endpoint answers: who may call it, which tenant's rows it can reach, which permission it needs. Public endpoints list exactly what they reveal. |
| S2 | **Object reference (IDOR).** An id or token from the client is always looked up together with the caller's tenant, or is itself the credential (hashed, random, at least 128 bits). |
| S3 | **Link tokens.** `secrets.token_urlsafe(32)`, only the SHA-256 hash stored, single use, expiry, bound to one record and one person, length checked before lookup, rate limited, same answer for unknown and wrong. |
| S4 | **Secrets in logs.** No token, password, PIN or key reaches logs or `api_error_log`, including URL paths (`_redact_path`) and request bodies (`_SCRUB_KEYS`, `_SECRET_PARTS`). Hosting access logs (Render) may still record full URLs: keep tokens out of query strings and treat the path token as short-lived. |
| S5 | **Injection.** SQL only through bound parameters. No user text in `text()` strings, email HTML without escaping, or shell commands. |
| S6 | **Stored XSS.** User text rendered by React as text only. No `dangerouslySetInnerHTML` with user data. Links from users accept `http` and `https` only, open with `rel="noopener noreferrer"`. |
| S7 | **Email content.** Emails to people outside the organisation carry only the minimum (reference, title, rating, due date, button). Every interpolated value is escaped. No record detail behind an unauthenticated link beyond what the email already showed. |
| S8 | **Business logic and races.** Single-use actions lock the row. Approvals check the current state and refuse a second decision. A public answer never moves a record backwards or skips the review step. |
| S9 | **Data isolation and lifecycle.** Deleted records, ended plans and removed owners close their open links and stop their emails. Tenant data never mixes in caches or queries. |
| S10 | **Abuse and denial of service.** Public endpoints rate limited. Honeypot answers silently. Every list and text input has a size limit. Queues have an attempt limit (no retry storm against the email provider). |
| S11 | **Host and URL trust.** Links in emails are built from configured `FRONTEND_URL`, never from the request's Host header. |
| S12 | **CSRF and CORS.** API calls use a bearer token, so cross-site forms cannot act. The only cookie is the httpOnly refresh token (`SameSite=None`), so any new cookie-authenticated endpoint must only issue tokens, never change data, and its answer must stay unreadable cross-site: CORS allows only `settings.allowed_origins`. |
| S13 | **Supply chain.** New dependencies named with the reason, version pinned, licence checked, and `npm ci` / `pip install` from the lock file. |
| S14 | **Obvious things.** Debug endpoints, default passwords, test keys, open admin routes, verbose error messages with stack traces: none in production code. |
| S15 | **New outbound service.** Monthly cost from the provider's pricing page, the free option it replaces, and the key added to the test blank list. |
| S16 | **Inbound webhooks.** Signature checked on the raw body before parsing, compared in constant time, timestamp within 5 minutes (no replay), a blank secret refuses every call, body size capped, rate limited, idempotent (the same event twice changes nothing). Tested with the provider's published example. |

---

## L. Lessons learned (newest last)

| Date | Check added or changed | Cause |
|------|------------------------|-------|
| 2026-11 | B14 | A new Settings tab shipped without a help entry and `test_help_coverage` failed. |
| 2026-12-01 | H2 | First batch 2 patch missed the staged deletion of a file. Built with `git diff HEAD --binary` since. |
| 2026-12-01 | H4 | A patch file was committed into the repo root. |
| 2026-12-01 | B10 | Batch 2 queue: an exception in one send never counted an attempt, so one bad row could block the queue head forever. Fixed in batch 3 (`record_send_error`). |
| 2026-12-01 | B10 | Batch 2 queue: the email went to the owner saved when the request was raised, even if the record's owner changed before sending. Fixed in batch 3 (re-check, cancel). |
| 2026-12-01 | S4 | Public token paths were written to `api_error_log` in full. Fixed with `_redact_path`. |
| 2026-12-01 | D5 | Batch 3 tests hung at session teardown: a 410 answer's background error-log write held a lock. |
| 2026-12-01 | D6 | Batch 3 tests raised MissingGreenlet after `expire_all()`. |
| 2026-12-01 | D7 | A killed test run left rows that caused false foreign key failures on the next run. |
| 2026-12-01 | H3 | A Python edit rewrote a CRLF file with LF endings, turning a 1-line change into a 530-line diff. |
| 2026-12-01 | B8, F11 | Owner date rule used the UTC date, so a workspace behind UTC could not pick its own "today" in the evening. Now the workspace date, shared with the page. |
| 2026-12-01 | B15 | Owner answer details came back in JSONB key order, not the form's order. |
| 2026-12-01 | F6 | Owner Follow-up title used `var(--navy)` and was invisible in dark mode. The same pattern exists in `TriageQueue.tsx`, `TokenManager.tsx` and `RecycleBinModal.tsx` (not yet fixed). |
| 2026-12-01 | S9, B10 | Review found that editing a record's owner left the old owner's queued email and open link alive, and a new owner of a still-escalated risk was never asked. Owner changes now close other owners' requests and ask the new owner once. |
| 2026-12-01 | F13 | Dark-mode titles fixed on Submissions Inbox, Submission Links and Recycle Bin (batch 4). Rule added so it does not come back. |
| 2026-12-01 | D8 | Batch 4 tests: plain parametrised tests placed first made every async teardown fail. |
| 2026-12-01 | B10 | A reminder needs a link, but only the link's hash is stored. The reminder issues a new link and keeps the first one valid (`prev_token_hash`), instead of storing raw tokens. |
| 2026-12-01 | B16 | Batch 4: a reminder due while the plan had ended closed the open link for good (`blocked_plan`), and a reminder went to the owner's old email after the owner list changed. Fixed in batch 5. |
| 2026-12-01 | A7 | The batch 5 inventory said the owner answer page accepted answers after the plan ended. It already refused them (as "invalid"); the grep missed `can_email`. Batch 5 only changed the message to "paused". |
| 2026-12-01 | C3 | First draft of migration 082 turned RLS on but missed the `REVOKE` block. Caught in self review before delivery. |
| 2026-12-01 | B10 | Writing the test script found that a new high severity incident sent its owner 2 emails (assigned and high severity), and answering one left the other live, so a reminder asked again. Now one email, and an answer closes the owner's other links for that record (batch 5b). |
| 2026-12-01 | F14 | Taxonomy: an invalid owner email showed its error only under the bottom Save button, so a user who clicked "Save now" at the top saw nothing happen (user report). Fixed in batch 5c. |
| 2026-12-01 | F15 | Owner answers reached the record but nobody was told; the team had to open Owner Follow-up to find them (user report). Fixed in batch 6 with the bell, sidebar count and Home line. |
| 2026-12-01 | F12 | An owner's "Not mine" answer and suggested owner were only on Owner Follow-up; the incident panel showed nothing, so the user thought it was lost (user report). Any answer that waits on a record now shows on that record's panel. Fixed in batch 6b. |
| 2026-12-01 | F14 | An Awaiting owner item said "Owner has no working email" but offered no way to fix it there; the user had to leave for Settings, Taxonomy (user report). A status that names a missing value now offers to fill it in where it is shown. Fixed in batch 6c. |
| 2026-12-01 | F15 | The top bar (z-index 5) tied with sticky table headers (z-index 5), so the bell list and other top bar menus opened under a table header (user report). The top bar now sits at 30, above sticky content and below modals (50) and panels. Any new sticky or layered element checks its z-index against the top bar. |
| 2026-12-02 | F16 | Incident AI analysis was saved but vanished on reopen: the panel read a cached list row and context without it (partner report). |
| 2026-12-02 | B5 | AI prompts never named the workspace currency, so the model wrote $ in a naira workspace (partner report). One prompt builder now adds it. |
| 2026-12-02 | S5, S7 | Public form and submission link emails put the submitter's name, description and staff notes into HTML unescaped (found while listing every email). Escaped, tests in `test_email_escape.py`. |
| 2026-12-08 | G7 | The brief button linked to a fixed `app.smartrisksheets.com`, not the configured app address (found while rebuilding the emails). Links now use `app_url()`. |
| 2026-12-08 | S5 | Report KPI colours came from the request body into a style attribute (found in the redesign review). Now passed through `safe_colour()`. |
| 2026-12-12 | B5, B17 | Report Builder called controlled risks High or Critical from their inherent band, so the summary said 7 high risks whose residuals were 3 to 6 (partner report). Reports now rate through `rated_band`. Top risks also assumed 5 bands when no matrix was set; now uses `band_count`. Dashboard KPI and snapshots count with `snapshot.count_rated_elevated` (migration 085). |
| 2026-12-13 | F17 | The Pulse notice showed axios's raw "Network Error" when the accept call got no answer (sandbox browser check). The page now maps it to the plain message. |
| 2026-12-14 | F18 | Sign-out on slow 3G sat on a blank screen: it awaited POST /auth/logout, then reloaded with nothing drawn until the app code downloaded (user report). Now it signs out at once (logout sent with keepalive), covers the page with "Signing you out", and index.html shows a spinner. |
| 2026-12-14 | F19 | First Analytics click on 3G felt slow (user report): one 264 KB gzipped main file held every page plus xlsx (about 875 KB source). Pages and xlsx now load on demand, and likely pages prefetch after the first screen unless Data Saver or 2G. |
| 2026-12-14 | F20 | On 3G, clicking Users changed the URL but kept the old page for 1 to 2 s (user report): React Router 7 runs each navigation as a React transition, which holds the old screen while the new page code downloads. Transitions are off, and loaded pages skip React.lazy's one-frame suspend. |
| 2026-12-14 | F21 | Pages looked blank while loading (user report): `.sr-spinner` is white, so on light pages the spinner was invisible. Replaced by PageLoader and a teal ring on 8 screens. |
| 2026-12-14 | F22 | New users on an empty workspace saw one-line "No ... yet" messages with no direction (user feedback). Added guided empty states on Risk Register, Incidents, Analytics, Report Builder and Users. |
| 2026-12-14 | F23 | The Help card (Explain) always opened 8 px below its button, so near the bottom of the screen it ran off the page (user report on the empty-page guide link). It now measures itself and flips above. |

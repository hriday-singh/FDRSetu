# Simplification Plan

Audit date: 31 October 2026. **Status: done** (31 October 2026). All seven steps below were built
with the defaults in section 4. Two things went further than planned:

- The submit, renewal and release forms faked their file uploads (and one uploaded blank PDFs).
  They now upload the real files people choose.
- Bugs found on the way: the case page's "Return" button sent `reject`; the field-correction dialog
  had no box for the corrected value; the calendar used a hardcoded "today"; the deposit list's
  type filter never matched; alert messages printed raw ISO dates.

The old screen specs that described the removed UI are in `docs/archive/frontend-specs-v1/`.

---

## 1. Backend: one process to launch

### What runs today

`launch.ps1` opens four windows:

| Process | Why it exists |
|---|---|
| SimBank (`services/simbank`, port 8001) | Fake bank: issues FDs, signs certificates, takes release instructions. Own DB, own migrations, own HTML templates. |
| API (port 8000) | The product. |
| Worker (`python -m app.jobs.worker`) | Polls the `jobs` table. Runs extraction, checks, seal check, release sends, lab runs, plus 3 daily jobs (lifecycle sweep, bank status sweep, SQLite backup). |
| Web (Vite, port 5173) | Frontend. |

### Plan

1. **Fold the worker into the API process.** Start the existing worker loop in a daemon thread from
   a FastAPI `lifespan` hook in `services/api/app/main.py`. Keep the `jobs` table and `enqueue()`
   as they are: every caller (`cases.py`, `documents.py`, `extraction.py`, `lab.py`,
   `lifecycle.py`, `release.py`, `seal.py`) stays untouched. Delete the Worker line from
   `launch.ps1`.
   - Why not FastAPI `BackgroundTasks`: jobs would be lost on restart and retries would vanish.
     The thread keeps the durable queue for free.
   - Ceiling: one API process = one worker thread. Fine for this scale; split back out only if
     extraction becomes slow enough to need its own machine.
2. **Mount SimBank inside the API** at `/simbank` (`app.mount("/simbank", simbank_app)`) instead of
   a separate server on 8001. Point `SIMBANK_URL` in `services/api/.env.example` at
   `http://localhost:8000/simbank`. SimBank keeps its own SQLite file and code; it just stops being a
   separate thing to launch.
3. **Drop the daily `backup_db` job.** **Default: remove.** It copies a SQLite file on a timer;
   that is an ops concern, not product behaviour.
4. **Keep:** JWT auth, rate limiting, input validation, audit log, error handlers. These are
   security and correctness, not layers.
5. **Result:** `launch.ps1` starts two things, API and Web.

Files touched: `services/api/app/main.py`, `services/api/app/jobs/worker.py` (expose a
`run_forever(stop_event)`), `services/api/app/jobs/scheduler.py` (drop backup),
`services/api/.env.example`, `launch.ps1`, `setup.ps1`, `README.md`.

---

## 2. Frontend audit: what is wrong

### 2.1 "Access restricted" everywhere (bug, not a permission problem)

- Every instrument row on the dashboard and calendar links to `/cases/:id`
  (`DashboardView.tsx:204,235,258,283,397,429,452,479`, `CalendarView.tsx:171,191`).
- `GET /cases/{id}` is staff-only (`routers/cases.py:42`, `Staff` guard). An institution user who
  clicks their own deposit gets a 403, which `CaseScrutinyView.tsx:62` turns into
  "Access Restricted: Scrutiny Officer Authorization Required".
- **Fix:** institution users never see a link to a page they cannot open. Give institutions a
  read-only **Deposit detail** page (instrument facts, documents, status, what happens next) built
  on the endpoints they can already call, and route their rows there. Staff keep `/cases/:id`.
- Same rule everywhere: the nav and every link are filtered by role, so "restricted" screens are
  unreachable by normal clicks.

### 2.2 Dashboard numbers disagree with the table

- `lifecycle_status` is `NULL` until a deposit is accepted (`models/core.py:155`). The table renders
  `StatusPill status={inst.lifecycle_status || 'active'}`, so a not-yet-accepted deposit **shows
  "Active"**, while `/dashboard/counts` counts it under nothing. Hence "5 instruments" next to
  "0 active, 0 expiring".
- The card titled **"Pending Releases"** shows `counts.released` labelled "Processed": the title
  and the number mean different things.
- Frontend reads `counts.critical_alerts`; backend sends `open_alerts`. That line is always
  "Awaiting scrutiny".
- **Fix:** one status a person can read, per deposit, derived in one place (see 2.4). Dashboard
  cards count exactly those statuses, and the table shows the same words. No fallback to `'active'`.

### 2.3 Too much technical text

Examples of what to remove or reword:

| Where | Today | Becomes |
|---|---|---|
| Top bar (`AppShell.tsx:112`) | "SimBank Protocol (Port 8001)" | removed |
| Institution profile | "SimBank Ed25519 Cryptographic Verification" | "Verified with bank" (or nothing) |
| Case view | "SimBank Cryptographic Certificate", "CERT-SIMBANK-VERIFIED" | "Bank confirmed this deposit on 12 Oct 2026" |
| Release desk | "Instruction Protocol: SimBank Node at http://localhost:8001" | removed |
| Scan loader | "SimBank Cryptographic Seal Verification" | "Checking with the bank" |
| Calendar header | "Automated surveillance of statutory deposit expiries across statutory notification windows (Clause 1.4)" | "Deposits maturing soon" |
| Dashboard subtitle | "Institution #3 · Role: institution" | institution name |
| Status pill | "Confirmed (SimBank)" | "Bank confirmed" |

Rule: the bank is a background check. It appears to the user only as "bank confirmed / not
confirmed / mismatch". No ports, URLs, key types, clause numbers, or IDs in body text.

### 2.4 `snake_case` on screen

Raw enum values are rendered directly, e.g. `{a.kind}` (`CalendarView.tsx:219`,
`DashboardView.tsx:315`), `{clause.state}`, `{d.reason}`, `({c.status})`, and
`k.replace(/_/g, ' ')` (`QueuesView.tsx:113`) which still gives lower-case jargon.

- **Fix:** one `labels.ts` in `src/lib/` mapping every enum the API sends (lifecycle status,
  decision status, confirmation status, alert kind, document kind, release status, queue name,
  role) to a plain English label. `StatusPill` and every table read from it. Unknown value falls
  back to sentence case, never underscores. One unit test asserts every enum in `api/schema.ts` has
  a label.

### 2.5 Dates

`formatDate` gives "30 Oct 2026" (`CalendarView.tsx:225` "Due: 30 Oct 2026"). Not checked page by
page whether any spot prints a raw ISO date ("2026-10-30"); the grep in the fix step covers that.

- **Fix:** one formatter, used everywhere: **"30 October 2026"**. In lists where the year is the
  current year: **"30 October"**. Relative hint where it helps: "30 October (in 12 days)".
  **Default:** no ordinal suffix ("30th"); `Intl` does not produce it and plain "30 October" reads
  cleanly. Grep for any `due_date`/`maturity_date` printed without `formatDate` and fix.

### 2.6 Dropdowns not using the custom component

Native `<select>` still in `InstrumentsView.tsx:96,111`, `RulesExplorerView.tsx:203,216,228`,
`ReasonModal.tsx:79`. `components/ui/SearchableSelect.tsx` exists. Swap all six to it (or a plain
`Select` variant of it for short lists).

### 2.7 Too many pages

Sidebar today has 13 entries: Dashboard, Triage queues, Case scrutiny, Release desk, New online
deposit, Submit legacy FDR, Request release, Master instruments, Institution 360, Maturity
calendar, Rules explorer, Admin and keys, Synthetic test lab.

**Default nav per role:**

| Institution | Scrutiny / Approver | Admin |
|---|---|---|
| Home (my deposits) | Home (work waiting for me) | everything staff has |
| Add a deposit (one page; online / existing FDR is a choice inside it) | Review queue | Users and settings |
| Release a deposit | All deposits | Rules (read-only) |
| | Maturing soon | |
| | Releases | |

- **Remove from nav:** "Synthetic test lab" (dev tool; keep route, admin-only, reached from Admin).
  "Institution 360" becomes a link from an institution's name, not a nav item. "Case scrutiny" is
  not a page you navigate to; you open a case from the queue.
- Merge "New online deposit" and "Submit legacy FDR" into **Add a deposit** with one first
  question: "Do you already have an FDR from the bank?"

### 2.8 Colour

Status colour is the main thing the eye scans, so it gets a fixed meaning:

| Meaning | Colour token | Statuses |
|---|---|---|
| Fine | success (green) | Active, Bank confirmed, Released |
| Needs attention soon | warning (amber) | Maturing in 30 days, Awaiting review |
| Problem | error (red) | Mismatch, Rejected, Matured and not renewed |
| In progress | accent (blue) | Submitted, Being checked, Release requested |
| Done / archived | neutral grey | Closed, Renewed (old copy) |

Remove the dedicated `simbank-*` colour tokens; the bank is not its own colour. All in
`styles/tokens.css`, no inline hex.

---

## 3. Order of work

1. Backend: worker thread + mount SimBank + launch script (small, unblocks everything).
2. `labels.ts` + date formatter + `StatusPill` rewrite (fixes underscores, dates, colours in one
   pass, since every page reads through them).
3. Role-filtered nav and links; institution Deposit detail page (kills "Access restricted").
4. Dashboard counts aligned with displayed statuses; fix `critical_alerts`/`open_alerts` and the
   "Pending Releases" card.
5. Copy pass: remove technical text listed in 2.3.
6. Replace six native selects.
7. Merge the two submit flows.

Each step ships with its unit tests (Vitest for web, Pytest for API) and passes lint + typecheck.

---

## 4. Open decisions (defaults already chosen)

1. **Institution dashboard cards.** Default: three cards only: *Total held* (₹), *Needs your
   action* (maturing in 30 days + documents asked for), *Releases in progress*. Then the deposit
   table.
2. **Staff dashboard cards.** Default: *Waiting for my review*, *Maturing in 30 days*,
   *Bank mismatches*, *Releases to approve*. Each card is a link to the filtered list.
3. **Status words shown to users.** Default single list: Submitted, Being checked, Needs
   documents, Accepted (active), Maturing soon, Matured, Release requested, Released, Renewed,
   Rejected. Confirm or rename.
4. **Rules explorer.** Default: admin-only, read-only. Hidden from scrutiny/approver.
5. **Test lab.** Default: admin-only, out of the nav.
6. **SimBank admin pages** (`services/simbank/app/templates`). Default: keep, reachable at
   `/simbank/admin` for demos; never linked from the product UI.
7. **Daily SQLite backup job.** Default: delete.
8. **Date format.** Default: "30 October 2026"; "30 October" inside current-year lists; no "30th".
9. **Legacy vs online submission.** Default: merge into one "Add a deposit" page.

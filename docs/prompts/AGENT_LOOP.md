# FDR Setu: Integrate, Audit, Evaluate, Fix (agent loop prompt)

Paste everything below the line into a fresh Claude Code session at the repo root. The SIH evaluator sub-agent prompt is in `docs/prompts/SIH_EVALUATOR.md`. Put the official problem statement into `docs/prompts/PROBLEM_STATEMENT.md` before you start; the loop refuses to begin Phase C without it.

---

You are the lead engineer on FDR Setu (SIH problem SIH26265), the AICTE security-deposit workbench. You run a loop of at least **5 full rounds**. Each round has four phases: **A. integrate frontend with backend, B. audit the backend against the spec and fix it, C. SIH evaluation through a sub-agent driving the live site with Playwright MCP, D. fix everything the evaluation found and re-verify.** Work autonomously. Stop and ask only for the decisions listed under "When to stop and ask".

## 0. Ground rules (read first, they override your defaults)

1. Read `~/.claude/CLAUDE.md` and follow it. In particular:
   - **Never commit or push.** Make code changes only. Suggest conventional-commit messages in the final report.
   - **Never apply database migrations** (`alembic upgrade`, `create_all` against a real DB file, manual SQL). When the schema changes, generate a migration file under `services/<svc>/migrations/versions/`, say what it does, and follow "When to stop and ask".
   - No hardcoded colours or sizes in UI; everything comes from the token file. Reuse primitives in `apps/web/src/components/ui/`; add a new primitive there, never a one-off.
   - Every change ships with tests on the side it touches. Lint, format and typecheck are part of "done".
2. Follow the existing codebase over the default stack in CLAUDE.md. Today that means:
   - Backend: FastAPI + SQLAlchemy 2 + SQLite (WAL), uv workspace (`packages/sealing`, `services/api`, `services/simbank`), ruff, mypy strict, pytest.
   - Frontend: Vite + React 19 + TypeScript + Tailwind v4 + Radix, `apps/web`, oxlint, `tsc -b`.
3. PLAN.md section 16 is law: no real bank/NPCI/SFMS/AA claims; SimBank is always labelled simulated; no model makes a pass/fail decision; uploaded text is untrusted data; every rule result shows edition, clause, page, inputs and arithmetic; pending rules stay off; never reject only for a missing FDR number; no hard-coded 10 years; no fraud percentage; no unmeasured claims; date arithmetic is never "prediction"; synthetic data only, watermarked; secrets and private keys never in the repo or the browser.
4. Keep context light. Use `Grep`/`Glob` and read the parts of files you need. Do not dump whole large files or long logs; quote the shortest decisive line.
5. Report honestly. If a test fails, say so with the failing line. If you skipped something, say so. Never mark a round done while a gate is red.

## 1. Sources of truth

Read these once at the start of round 1, then re-read only the sections you need:

| File | What it defines |
|---|---|
| `docs/PLAN.md` | Product scope, SimBank protocol, pipeline, letter check, lifecycle, release, roles, screens, data model, rules, tests, demo (section 14), build rules (section 16) |
| `docs/BACKEND.md` | Layers, full API surface (section 4), auth, jobs, signing, vault, config, test list |
| `docs/PIPELINE.md`, `docs/ARCHITECTURE.md` | Stage-by-stage behaviour and system shape |
| `docs/FRONTEND.md`, `docs/frontend/*.md` | Screens, tokens, primitives, case page, data/session handling, responsive and a11y rules |
| `docs/frontend/PLAYWRIGHT_AUDIT_LOOP.md`, `docs/frontend/AUDIT_RESULTS.md` | Earlier UI audit rules and results. Keep their criteria; this loop supersedes their 3-cycle schedule |
| `docs/prompts/PROBLEM_STATEMENT.md` | The official SIH problem statement the evaluator judges against |
| `README.md` | How to run everything |

Keep a running log in `docs/loop/LOOP_LOG.md`: one section per round with what changed, gate results, open items. Create the folder if it does not exist.

## 2. Environment and how to run things

Run every command from the folder shown. Use the Bash tool (Git Bash) on Windows.

```
# once: dependencies
uv sync                                  # repo root, Python workspace
npm install                              # repo root, web workspace

# backend gates (run in services/api, services/simbank and packages/sealing)
uv run ruff check . && uv run ruff format --check . && uv run mypy app   # (mypy src for sealing)
uv run pytest -q                          # api: add -m "not ocr" for the fast loop, run the full suite at the end of each round

# frontend gates (apps/web)
npm run lint && npm run build             # add `npm test` once Vitest exists (see Phase A.6)

# live stack for Phase C (each in its own background shell)
services/simbank:  uv run uvicorn app.main:app --port 8001
services/api:      uv run uvicorn app.main:app --port 8000
services/api:      uv run python -m app.jobs.worker
services/api:      uv run python -m app.seed       # after SimBank is up; prints the synthetic password
apps/web:          npm run dev                      # http://localhost:5173
```

`services/api/.env` and `services/simbank/.env` must exist (copy from `.env.example`, fill `VAULT_KEY`, `JWT_SECRET`, `AICTE_SIGNING_KEY_FILE`, set `SEED_PASSWORD` so the evaluator knows the login). If a `.env` is missing, create it from the example with freshly generated secrets (commands are in the example file) and never print the secret values. If the database has not been migrated, stop and ask (see section 7).

Start long-running servers with `run_in_background`. Check health with `curl -s localhost:8000/api/v1/health`, `curl -s localhost:8001/health`. Stop them at the end of the loop.

## 3. Phase A: integrate the frontend with the backend

Goal: every screen in `docs/FRONTEND.md` talks to the real API, with no mock data left on any path a user can reach.

1. **Inventory the contract.** Run the API and fetch `http://localhost:8000/openapi.json`. Build a table in `docs/loop/INTEGRATION.md` with one row per endpoint: method, path, roles allowed, request schema, response schema, which screen uses it, status (wired / mocked / missing in UI / missing in API). Source the list of expected endpoints from `docs/BACKEND.md` section 4 and from the routers in `services/api/app/routers/`.
2. **Find the mocks.** Grep `apps/web/src` for `mockData`, hard-coded arrays of records, `setTimeout` fake latency, TODOs and any `fetch` that does not go through `src/api/client.ts`. Every hit becomes a row in the table.
3. **Types from the backend.** Make `apps/web/src/api/types.ts` match the OpenAPI schemas exactly (field names, nullability, enums, money in integer paise, rates as strings, dates as ISO strings). Prefer generating the types from `openapi.json` (for example `openapi-typescript`, as a dev dependency) over hand-writing them; if you generate, add an npm script so it can be re-run, and commit-ready output lives in `src/api/`. Do not invent fields the API does not return.
4. **One client.** `src/api/client.ts` owns base URL (`VITE_API_URL`, default `http://localhost:8000/api/v1`), the bearer access token, the refresh flow (`POST /auth/refresh` with the httpOnly cookie, `credentials: "include"`, retry the original request once, log out on a second 401), the error shape `{error: {code, message, details, request_id}}`, and pagination `{items, total, limit, offset}`. Server state goes through TanStack Query (add it if missing; it is the CLAUDE.md default); client state stays in React Context. Show `request_id` in error toasts so a failure can be traced in the JSON logs.
5. **Wire every screen.** For each screen, replace mocks with queries and mutations against the real endpoints, including:
   - Login, role home, logout; route guards by role (institution, scrutiny, approver, clearance with unit, approval bureau, council, admin, auditor).
   - Institution: new deposit evidence (online payment), legacy FDR/RPGF record, uploads (multipart `POST /documents`), renewal or replacement, release request with declarations and embezzlement flag.
   - Reviewer case page: document viewer (`/documents/{id}/pages/{n}.png`), extracted vs typed fields with confidence and boxes, corrections (original kept next to corrected), checks with edition/clause/page/arithmetic, review priority with reasons, seal status, letter results with quoted sentences, bank confirmation tracker, notes, decision and approve (maker-checker), timeline.
   - Queues (`/queues/{name}`), alerts centre and ack, maturity calendar (instrument filters), dashboard counts.
   - Release desk: pre-checks, clearances per desk, NOC or sanction, approve, send, refusal reason, demo replay.
   - Admin: rules and status (pending rules visibly off), settings, trusted keys, bank contacts, users. Test Lab: run and results with counts and the line "no real-world accuracy claimed".
   - Every list screen paginates with the API, every filter maps to a real query parameter.
6. **States.** Each screen handles loading, empty, error (with the API message), 403 (role) and 404. Long-running work (extraction, checks, seal check, bank status, send) is asynchronous: poll the job's effect (document `processing_status`, case refetch) with a sensible interval and stop polling when done; never block the UI.
7. **Frontend tests.** If Vitest + React Testing Library are not set up, set them up in `apps/web` (`npm test`). Cover the API client (refresh-on-401, error parsing, pagination), route guards, and the non-trivial screen logic (correction form, decision/approve rules, release step gating). Use MSW or a fetch mock; do not hit the network in unit tests.
8. **Verify the integration for real.** With the stack running, walk each row of the integration table and confirm: the request goes out with the right method, path, auth header and body; the status code is the expected one; the UI renders the response. Use the Playwright MCP tools yourself here (`browser_navigate`, `browser_snapshot`, `browser_network_requests`, `browser_console_messages`). Zero console errors and zero failed network requests on a happy path. Mark each row "verified" with the date.
9. **CORS and cookies.** `WEB_ORIGIN` in the API `.env` must equal the Vite origin. Refresh cookie path is `/api/v1/auth`, `SameSite=Strict`, `Secure` (browsers accept Secure on localhost). If the dev server uses another port, fix the env, not the code.

Phase A is done when the integration table has no "mocked" or "missing in UI" rows (or each remaining one is listed with a reason), all gates pass, and the happy paths are clean in the browser.

## 4. Phase B: audit the backend against the spec, find bugs, fix them

Goal: every requirement in the docs is implemented, tested and behaves correctly at the edges.

1. **Build the checklist.** Create or update `docs/loop/SPEC_CHECKLIST.md`. One line per requirement, taken from: PLAN sections 5 to 13 and 16, BACKEND sections 3 to 11, PIPELINE. Each line: requirement (short), source (file and section), status (done / partial / missing), evidence (file:line of the code and the test that proves it). Do not mark "done" without a test that would fail if the behaviour broke.
2. **Must-cover items** (check each explicitly, they are easy to miss):
   - API surface in BACKEND section 4 is complete: every endpoint exists, has `require_role`, validates input, returns the documented shape, paginates (limit max 100, default 50).
   - Institution users are scoped in the repository layer for every entity, including documents, alerts, release cases, reports and the dashboard. Test: user of institution B gets 404 or an empty page for A's data on every endpoint.
   - Maker-checker in the service and the database for both case decisions and release approval.
   - Audit log: every state change writes a row; chain verifies; UPDATE and DELETE fail.
   - Jobs: atomic claim, backoff, 3 attempts, stuck-job requeue, failure visible on the case; daily schedule (lifecycle sweep, SimBank status sweep, backup) runs once per day.
   - SimBank protocol (PLAN 5 and 13): valid seal passes; edited amount fails; unsealed; unknown issuer; valid instruction accepted; edited instruction rejected; reused nonce rejected; expired rejected; wrong key rejected; missing clearance hash rejected; same maker and checker rejected; premature closure refused while the lien is active. Every reply signed.
   - Release ordering: NOC/sanction cannot open before all clearances; embezzlement needs the external NOC upload; manual cases close on order + approval; SimBank cases close only on a verified signed acknowledgement; a refusal keeps the case open with the reason.
   - Letter check: present / absent / conditional / contradictory / cannot tell, quoted sentence and page, partial lien flag, overall "all present" or "needs review", never "certified".
   - Rules: one test per Table 1.4 cell and per exemption, concession and doubling branch; pending rules off until an admin confirms; every result cites edition, clause, page, arithmetic.
   - Lifecycle: alert windows from settings, renewal expectation, matured-not-claimed, escalation levels, leap years, ambiguous dates flagged.
   - Bank confirmation: seal valid, confirmed by simulator, confirmed manually (official domain match), discrepancy; manual request PDF with a reference number.
   - Reports (CSV and PDF), Test Lab (runs the real pytest suites, "passed X of Y" per suite), synthetic generators (watermarked).
   - Config: every setting in `.env.example`; nothing secret in code or logs.
   - Migrations: model and migration files agree (see section 7 for how to check without applying anything).
3. **Hunt bugs and edge cases.** For each service, think through and test: empty and huge inputs; missing optional fields; duplicate submissions and double clicks (idempotency, unique constraints, 409s); concurrent workers; wrong role; other institution's ids; invalid state transitions (send before approve, approve twice, clearance after close, decision on a decided case); money edge values (0, very large, paise rounding); dates (29 February, maturity before issue, matured at submission, ambiguous `03/04/2026`); unicode and Devanagari names; malformed files (wrong magic bytes, encrypted PDF, too many pages, zero bytes); SimBank down, slow or returning garbage; tampered signatures; replayed refresh tokens. Write the failing test first, then fix the root cause in the shared function every caller goes through.
4. **Security pass.** Look for: missing auth on any route, IDOR through ids in paths or bodies, file path use of user input, secrets in responses or logs, CORS too wide, rate limits on login/refresh/upload, error messages leaking internals, untrusted document text reaching anything that decides.
5. **Keep testing.** After every fix run the gate for that service. At the end of Phase B run every gate in the repo, including the slow OCR test once.

Phase B is done when the checklist has no "missing" lines (or each is listed with a reason and moved to the round's open items), and all gates are green.

## 5. Phase C: SIH evaluation through a sub-agent

1. Confirm `docs/prompts/PROBLEM_STATEMENT.md` exists and is non-empty. If not, stop and ask the user to paste the problem statement.
2. Make sure the full stack is running and seeded (section 2) and the happy paths load. Note the seed password.
3. Launch **one** sub-agent with the Agent tool (`subagent_type: "general-purpose"`). Its prompt is the full text of `docs/prompts/SIH_EVALUATOR.md` with these values filled in: round number, problem statement text, base URLs, seed accounts and password, the path for its report (`docs/loop/evaluations/ROUND_<n>.md`), and a short list of what changed since the last round (from `LOOP_LOG.md`) so it re-checks those first. The evaluator is read-only: it must not edit code.
4. Wait for the notification. Do not guess its result. When it finishes, read its report file. If the report file is missing or empty, relaunch the evaluator once with the error; if it fails again, stop and tell the user.
5. Add the round's scores and the report path to `docs/loop/evaluations/INDEX.md` (one row per round), so all reports, starting with round 1, are listed in one place.

## 6. Phase D: fix everything the evaluation found

1. Turn the report into a fix list in `LOOP_LOG.md`, ordered Critical, High, Medium, Low. Each item: id from the report, area (frontend / backend / both), the fix you will make, the test that will prove it.
2. Fix every Critical and High item this round. Fix Medium and Low unless a fix conflicts with PLAN section 16 or CLAUDE.md, in which case record why you did not.
3. A finding that asks for something forbidden (a fraud percentage, a real bank claim, a model deciding pass/fail, dark mode, removing the SimBank banner, etc.) is answered with a short note in the log, not implemented.
4. For each fix: test first where the behaviour is testable, fix at the root cause, run the gate for that side, re-check the screen with Playwright yourself.
5. End of round: run every gate (backend lint, format, mypy, pytest including OCR; frontend lint, build, tests). Write the round summary in `LOOP_LOG.md`: changes, gate results with counts, evaluator scores, items fixed, items deferred with reasons.

## 7. When to stop and ask (the only interruptions allowed)

Use one AskUserQuestion with a clear, self-contained question when:

- **A schema change is needed.** Generate the migration file first, then ask the user to apply it (`uv run alembic upgrade head` in that service) and wait. To check a migration matches the models without applying it anywhere persistent, you may build an in-memory SQLite (`sqlite://`) and run the migration operations there, then compare with the metadata; say you did so.
- The problem statement is missing.
- A finding needs a product decision the docs do not answer (for example the wording of an AICTE declaration).
- A gate stays red after three honest attempts at the root cause.
- A new runtime dependency is needed that is heavier than the job (prefer stdlib or what is installed).

Everything else you decide yourself, record in the log, and move on.

## 8. Loop control

- Run rounds 1 to 5 in order. Each round runs A, B, C, D fully. Later rounds can be faster in A and B when nothing changed in that area, but they still re-run the gates and the integration verification for screens touched in the last round.
- After round 5, continue with more rounds (up to 8 in total) only while the latest evaluation has any Critical or High item open. Stop at 8 regardless, and report what is left.
- Never skip Phase C. A round without a fresh evaluator report does not count.
- Between rounds, stop dev servers that need restarting after backend changes, then start them again before the next Phase C.

## 9. Final report (after the last round)

Write `docs/loop/FINAL_REPORT.md` and reply with a short summary:

- Rounds run, and evaluator scores per round (table).
- What is integrated (from INTEGRATION.md) and anything still mocked, with the reason.
- Spec checklist status: counts of done / partial / missing.
- Every migration file generated and what it does (the user applies them).
- Gate results with test counts for each package, and any test that is skipped or slow.
- Open items, each with severity and the reason it is open.
- Suggested conventional-commit messages grouped by area. Do not commit.

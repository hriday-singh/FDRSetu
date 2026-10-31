# Backend

FDR Setu API and SimBank. Python, FastAPI, SQLAlchemy, SQLite. One process: the API runs background jobs in a thread and hosts SimBank at `/simbank`.

---

## 1. Stack

| Need | Choice |
|---|---|
| Language | Python 3.12, managed with `uv` |
| Web | FastAPI + uvicorn |
| ORM and migrations | SQLAlchemy 2 (typed) + Alembic |
| Validation and settings | Pydantic v2 + pydantic-settings |
| Database | SQLite, one file per service |
| Auth | PyJWT (HS256 access + refresh), argon2-cffi |
| Crypto | `cryptography` (Ed25519 for seals and instructions, AES-GCM for the vault) |
| Rate limiting | slowapi |
| Scheduling | The job table itself: the job thread queues each daily job once per day |
| PDF read | PyMuPDF (text layer, render pages, metadata) |
| PDF signature check | pyHanko (institution-signed PDFs, clause 1.4.3) |
| PDF write | PyMuPDF (request letters, SimBank certificates), segno for QR images |
| OCR and extraction | See `PIPELINE.md`: RapidOCR + ONNX Runtime, OpenCV, zxing-cpp, rapidfuzz, imagehash |
| Logging | stdlib `logging` with a JSON formatter, request id per request |
| Tests | pytest + httpx `TestClient` |
| Lint and types | ruff (lint + format), mypy strict |

Optional extras, off by default: scikit-learn for the experimental Isolation Forest tab, PaddleOCR-VL for a GPU extraction fallback.

---

## 2. SQLite setup

Set on every connection in `db.py`:

```
PRAGMA journal_mode = WAL;        -- readers never block the writer
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;       -- wait for the write lock instead of failing
PRAGMA synchronous = NORMAL;      -- safe with WAL
```

Rules that keep SQLite happy

- Short write transactions. No network call or OCR inside a transaction.
- Use database constraints where they fit: `CHECK`, `UNIQUE`, foreign keys, triggers. Examples:
  - No `UNIQUE` on instrument (bank, number). A release package legitimately repeats its original record, so duplicates are a flag, not a constraint.
  - `CHECK (approved_by IS NULL OR approved_by <> prepared_by)` on `release_case`.
  - Triggers that raise on `UPDATE` or `DELETE` of `audit_log`.
- Indexes, listed in the migration that creates the table: `instrument(institution_id)`, `instrument(maturity_date)`, `instrument(lifecycle_status)`, `instrument(bank, number)`, `document(sha256)`, `alert(status, due_date)`, `job(status, run_after)`, `check_result(instrument_id)`, `audit_log(entity, entity_id)`.
- Migrations are generated with Alembic (`render_as_batch=True` for SQLite ALTER support) and applied by hand. CI never applies them.

---

## 3. Layers

```
routers/        HTTP only: parse, Depends(role), call service, return schema
services/       business rules, workflow, maker-checker, one transaction per call, audit rows
repositories/   SQLAlchemy queries, pagination, filters
pipeline/       pure functions, no DB access
storage/        vault encrypt/decrypt, file ids
audit/          write(actor, action, entity, old, new, reason, rule_version)
jobs/           background job loop (started by main.py), handlers, daily schedule
rules/          JSON files + loader + tests
```

A route never imports a repository directly.

---

## 4. API surface

All under `/api/v1`. Every list endpoint takes `limit` (max 100, default 50) and `offset`, and returns `{items, total, limit, offset}`.

| Area | Endpoints |
|---|---|
| auth | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| institutions | `GET /institutions`, `GET /institutions/{id}`, `POST /institutions` (admin) |
| applications | `GET/POST /applications`, `GET /applications/{id}` |
| instruments | `GET /instruments` (filters), `POST /instruments`, `GET /instruments/{id}`, `GET /instruments/{id}/chain`, `POST /instruments/{id}/renewal` |
| documents | `POST /documents` (multipart), `GET /documents/{id}`, `GET /documents/{id}/file`, `GET /documents/{id}/pages/{n}.png` |
| cases | `GET /cases/{id}`, `POST /cases/{id}/fields/{field}/correct`, `POST /cases/{id}/notes`, `POST /cases/{id}/decision`, `POST /cases/{id}/approve` |
| queues | `GET /queues/{name}` |
| bank confirmation | `POST /instruments/{id}/seal-check`, `POST /instruments/{id}/bank-status`, `POST /instruments/{id}/confirmation-request` (PDF), `POST /instruments/{id}/confirmation-reply` |
| release | `POST /release`, `GET /release/{id}`, `POST /release/{id}/clearances`, `POST /release/{id}/order`, `POST /release/{id}/approve`, `POST /release/{id}/send` |
| alerts | `GET /alerts`, `POST /alerts/{id}/ack` |
| dashboard and reports | `GET /dashboard/counts`, `GET /reports/{name}?format=csv|pdf` |
| rules | `GET /rules`, `GET /rules/{id}`, `POST /rules/{id}/status` (admin) |
| admin | users, settings, trusted keys, bank contacts |
| test lab | `POST /lab/run`, `GET /lab/results` |
| health | `GET /health` |

Error shape, from one exception handler:

```json
{ "error": { "code": "RELEASE_BLOCKED", "message": "Second approver required", "details": {}, "request_id": "..." } }
```

Validation errors use the same shape with `code: "VALIDATION_ERROR"` and field details.

---

## 5. Auth and roles

- `POST /auth/login` returns an access token (15 min) in the body and sets a refresh cookie (7 days, httpOnly, Secure, SameSite=Strict, path `/api/v1/auth`).
- Refresh tokens are stored hashed, rotated on each use; reuse of an old one revokes the family.
- `require_role(*roles)` dependency on every route. Institution users are scoped to their institution in the repository layer, so a missing check in a route cannot leak another institution's data.
- Maker-checker checked in the service and in the database.

---

## 6. Background jobs

No Redis, no Celery. A `job` table in SQLite.

```
job(id, kind, payload_json, status, attempts, run_after, locked_at, error, created_at)
```

- API inserts a job in the same transaction as the upload.
- The job thread (`app/jobs/worker.py`, `run_forever`, started from the FastAPI lifespan in `app/main.py`) claims one job atomically: `UPDATE job SET status='running', locked_at=now WHERE id = (SELECT id FROM job WHERE status='queued' AND run_after <= now ORDER BY id LIMIT 1) RETURNING *`.
- Failures retry with backoff up to 3 attempts, then status `failed` with the error shown on the case.
- Stuck jobs (`running` with old `locked_at`) are requeued when the server starts.
- Job kinds: `extract_document`, `run_checks`, `seal_check`, `bank_status`, `send_release`, `render_report`.
- Daily jobs: maturity alerts and escalation (`lifecycle_sweep`), bank status check (`bank_status_sweep`). Database backups are left to operations.

Ceiling: one thread handles jobs in sequence. If the queue grows, run a second API process or move `run_forever` into its own process; claiming is already safe.

Tests do not start the thread (`TestClient` is used without `with`), and call `worker.drain()` to run queued jobs.

---

## 7. Signing (`packages/sealing`)

```python
def canonical(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
```

- `sign(obj, private_key, key_id)` adds `key_id`, signs `canonical(obj without signature)`, adds base64 `signature`.
- `verify(obj, trusted_keys)` looks up `key_id`, verifies, returns the payload or raises.
- No floats in signed objects. Money in paise, rate as a string.
- Release instruction: nonce is 16 random bytes, `expires_at` 15 minutes after `issued_at`.

---

## 8. Vault

- File id: random UUID. Path: `vault/ab/cd/<uuid>.bin`.
- Encryption: AES-256-GCM, 12-byte random nonce stored with the file, key from `VAULT_KEY`.
- SHA-256 of the original bytes stored on `document` before encryption.
- Page images for the viewer are rendered on demand and cached in the vault (also encrypted).

---

## 9. SimBank

Separate FastAPI app, same patterns, own `simbank.db`, own key. Endpoints in PLAN.md section 5. Admin pages are server-rendered Jinja templates (list FDs, trigger events, audit), so SimBank needs no frontend build. Every response and page carries the "SIMULATED BANK for demonstration" banner.

---

## 10. Config (`.env.example`)

```
DATABASE_URL=sqlite:///./fdrsetu.db
VAULT_DIR=./vault
VAULT_KEY=                    # 32 bytes, base64
JWT_SECRET=
ACCESS_TOKEN_MINUTES=15
REFRESH_TOKEN_DAYS=7
AICTE_SIGNING_KEY_FILE=       # Ed25519 private key, outside the repo
AICTE_KEY_ID=aicte-1
SIMBANK_URL=http://localhost:8000/simbank   # SimBank is hosted by the API
WEB_ORIGIN=http://localhost:5173
UPLOAD_MAX_MB=20
UPLOAD_MAX_PAGES=30
OCR_LANGS=en,devanagari
```

---

## 11. Tests

- Rules: one test per Table 1.4 cell, exemption, doubling, concession (pending stays off), part payments.
- Pipeline stages: unit tests on fixtures in `data/synthetic/`.
- Sealing: every pass and fail case in PLAN.md section 13 (edited amount, reused nonce, expired, wrong key, same maker and checker, premature closure).
- Services: maker-checker, release ordering (NOC step cannot open before clearances), lifecycle transitions, alert windows.
- API: one happy path and the main refusal per router, through `TestClient` on a temporary SQLite file.
- Audit: chain verifies; UPDATE and DELETE on `audit_log` fail.
- The Test Lab page reads the same suites.

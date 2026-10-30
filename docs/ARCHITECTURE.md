# Architecture

How FDR Setu is put together. Scope, rules and the data model live in `PLAN.md`; this file covers structure, boundaries and runtime.

---

## 1. Shape

Four processes, two databases, one file vault. Everything runs on one machine for the prototype.

```mermaid
flowchart TB
  subgraph Browser
    WEB[React app]
  end

  subgraph FDR_Setu[FDR Setu host]
    API[API process<br/>uvicorn, FastAPI]
    WRK[Worker process<br/>job runner + scheduler]
    DB[(fdrsetu.db)]
    VAULT[(vault/<br/>AES-GCM files)]
    KEYS[[aicte signing key<br/>env / key file]]
  end

  subgraph SimBank_host[SimBank, separate service]
    SB[SimBank API + admin pages]
    SBDB[(simbank.db)]
    SBKEYS[[simbank signing key]]
  end

  WEB -- HTTPS, JSON, JWT --> API
  API --- DB
  API --- VAULT
  WRK --- DB
  WRK --- VAULT
  API -. signs with .-> KEYS
  API -- release instruction --> SB
  WRK -- certificate fetch, status check --> SB
  SB --- SBDB
  SB -. signs with .-> SBKEYS
```

Why this shape

- API stays fast. OCR and bank calls run in the worker, never in a request.
- SimBank is a separate service with its own database and keys, so the protocol is real: FDR Setu can only trust what SimBank signs.
- One worker process owns the scheduler. No duplicate alerts when the API runs more than one uvicorn worker.

---

## 2. Repo layout

```
fdr-setu/
  README.md
  docs/                      PLAN, ARCHITECTURE, FRONTEND, BACKEND, PIPELINE
  apps/web/                  React + TypeScript + Vite
  services/api/              FastAPI portal API, pipeline, rules, worker
    app/
      main.py                app factory, middleware, router mount
      config.py              pydantic-settings, reads .env
      db.py                  engine, session, SQLite pragmas
      routers/               thin HTTP layer
      services/              business logic
      repositories/          queries
      models/                SQLAlchemy models
      schemas/               Pydantic request/response models
      pipeline/              intake, extract, compare, duplicates, dates, amount, flags, letter, seal
      rules/                 versioned JSON rules + loader
      storage/               vault read/write, encryption
      audit/                 hash-chained audit writer
      jobs/                  worker loop, job handlers, scheduler
    migrations/              Alembic revisions (generated, applied by hand)
    tests/
  services/simbank/          FastAPI simulated bank
    app/
    templates/               server-rendered admin pages
    tests/
  packages/sealing/          tiny Python package: canonical JSON, Ed25519 sign/verify
  data/synthetic/            generated documents, records, letters (watermarked)
  tools/                     synthetic generators, test runners
  .env.example
```

`packages/sealing` is the one shared piece. Both services import it so canonical JSON and signature checks can never drift apart. TypeScript types for the web come from the API's OpenAPI spec, not a shared package.

---

## 3. Layers inside the API

```mermaid
flowchart LR
  R[routers<br/>parse, auth, validate] --> S[services<br/>rules, workflow, maker-checker]
  S --> RP[repositories<br/>SQLAlchemy queries]
  RP --> DB[(SQLite)]
  S --> P[pipeline<br/>pure functions]
  S --> ST[storage<br/>vault]
  S --> AU[audit<br/>append-only]
```

- Routers hold no business logic. They validate input with Pydantic, check the role, call one service function.
- Services own transactions. One service call is one database transaction plus its audit rows.
- Pipeline stages are pure functions: input in, result out. Easy to unit test and to rerun with a new rule version.

---

## 4. Data storage

One SQLite file per service. Details of pragmas and concurrency in `BACKEND.md`.

| Store | Holds | Notes |
|---|---|---|
| `fdrsetu.db` | All tables in PLAN.md section 11, plus `job` and `refresh_token` | WAL mode, foreign keys on |
| `vault/` | Uploaded originals, generated PDFs | Encrypted at rest, file name is a random id, never the user's file name |
| `simbank.db` | fd, certificate, event, used_nonce, instruction_log, key | Separate file, separate process |

Money is stored as integer paise. Dates are ISO `YYYY-MM-DD`. No floats in signed payloads (interest rate is a string like `"7.00"`), because float formatting breaks canonical JSON.

Backups: SQLite online backup (`sqlite3 fdrsetu.db ".backup backup.db"`) on a schedule, plus a copy of `vault/`. Both are needed together.

---

## 5. Trust boundaries

```mermaid
flowchart LR
  subgraph Untrusted
    UP[Uploaded files and their text]
    BR[Browser input]
    SBR[SimBank responses]
  end
  subgraph Checked
    V[Pydantic validation<br/>role checks]
    SIG[Ed25519 verify<br/>trusted key directory]
    OCR[Extraction<br/>values only, never instructions]
  end
  subgraph Trusted
    CORE[Services + DB]
  end
  BR --> V --> CORE
  UP --> OCR --> CORE
  SBR --> SIG --> CORE
```

- Document text is data. It never changes rules, sends messages or approves anything.
- A SimBank response counts only if its signature verifies against a key in the trusted key directory.
- No model makes a pass or fail decision (PLAN.md section 16).

---

## 6. Security

- Auth: JWT access token (15 min, kept in memory in the browser) and refresh token (7 days, httpOnly, Secure, SameSite=Strict cookie, rotated on use, stored hashed in `refresh_token`).
- Passwords: Argon2id.
- Roles from PLAN.md section 9, enforced per route by one dependency, and again in services for maker-checker.
- Maker-checker also enforced in the database: `CHECK (approved_by <> prepared_by)` on `release_case`.
- Audit log: append-only, hash-chained. SQLite triggers reject UPDATE and DELETE on `audit_log`.
- Files: AES-256-GCM with a key from env. SHA-256 is computed on the original bytes before encryption. Downloads go through the API with a role check; there are no public file URLs.
- Signing keys: Ed25519 private keys from env or a key file outside the repo. Never sent to the browser, never logged.
- Rate limits on login, refresh and upload.
- Upload limits: allowed types checked by magic bytes, not extension; size cap; page cap.
- CORS: only the web origin.

---

## 7. Key flows

Seal check and release are drawn in `README.md`. Bank status check:

```mermaid
sequenceDiagram
  participant S as Scheduler (worker)
  participant B as SimBank
  participant D as fdrsetu.db
  S->>D: Active instruments with simbank_fd_number
  loop each instrument
    S->>B: GET /fd/{fd_number}/status
    B-->>S: Signed status
    S->>S: Verify signature
    alt lien lost, closed or facility taken
      S->>D: Critical alert + audit row
    else fine
      S->>D: bank_confirmation "Confirmed as of date (simulator)"
    end
  end
```

---

## 8. Scale and limits

Sized for one bureau: thousands of institutions, tens of thousands of instruments, tens of concurrent officers. SQLite handles that comfortably.

Known ceilings and the upgrade path if they ever bite:

- SQLite allows one writer at a time. WAL plus short transactions keeps this invisible at bureau scale. If write contention shows up, move to PostgreSQL; SQLAlchemy models and Alembic migrations carry over.
- One worker process runs jobs one at a time per handler. OCR on CPU is about one to a few seconds a page. If the queue backs up, run more worker processes; job claiming is already atomic.
- Vault is a local folder. If files must live on shared storage, swap the storage module for an S3-compatible bucket.
- Everything is stateless across requests except the database and vault, so the API can run several uvicorn workers.

---

## 9. Integration (future scope)

- AICTE portal: import institutions and applications by permanent id instead of typing them. Needs an authorised feed.
- Real banks: adopt the SimBank protocol (sealed certificate, signed status, signed release). Until then, manual confirmation stays.
- No real bank, NPCI, SFMS or Account Aggregator claims anywhere.

# FDR Setu

Security Deposit / FDR Management Portal for the AICTE Regulation Bureau.
SIH 2026, problem statement SIH26265.

FDR Setu tracks every security deposit from submission to release. It reads and checks the evidence documents, applies the handbook rules and cites the clause for every result, and keeps "submitted by the institution" separate from "confirmed by the bank".

Status: backend steps 1-13 built, including rules, reviews, lifecycle, release desk, reports, and Test Lab. `docs/PLAN.md` is the source of truth.

---

## How it is built

Three parts, all local, no cloud call in the live path.

| Part | What it is | Stack | Port |
|---|---|---|---|
| Web | Portal UI for institutions, officers, admins | React, TypeScript, Vite, Tailwind, Radix | 5173 |
| API | Portal API, document pipeline, rules, lifecycle, release | Python, FastAPI, SQLAlchemy, SQLite | 8000 |
| Worker | Extraction jobs, alerts, scheduled bank checks | Same codebase as API, separate process | none |
| SimBank | Clearly labelled simulated bank: sealed certificates, status, release | Python, FastAPI, SQLite (own file, own keys) | 8001 |

OCR: PyMuPDF text layer first, RapidOCR (PP-OCRv5 models on ONNX Runtime) for scans and photos. Details and the research behind it in `docs/PIPELINE.md`.

---

## System at a glance

```mermaid
flowchart LR
  subgraph Users
    INST[Institution user]
    OFF[Scrutiny / approving officers]
    ADM[Admin / auditor]
  end

  WEB[Web app<br/>React + Vite]
  API[FDR Setu API<br/>FastAPI]
  WRK[Worker<br/>jobs + alerts]
  DB[(fdrsetu.db<br/>SQLite)]
  VAULT[(Document vault<br/>encrypted files)]
  SB[SimBank<br/>simulated bank]
  SBDB[(simbank.db<br/>SQLite)]

  INST --> WEB
  OFF --> WEB
  ADM --> WEB
  WEB -- REST + JWT --> API
  API --> DB
  API --> VAULT
  WRK --> DB
  WRK --> VAULT
  API -- signed release instruction --> SB
  WRK -- signed status check --> SB
  SB --> SBDB
```

---

## Document pipeline

Every stage writes its inputs, outputs, rule version and result to the case.

```mermaid
flowchart TD
  UP[Upload PDF / JPG / PNG] --> S1[1. Intake<br/>hash, classify, packet check, PDF signature]
  S1 --> S2[2. Extraction<br/>text layer or OCR, fields with confidence]
  S2 -->|low confidence on critical field| FIX[Reviewer correction]
  FIX --> S3
  S2 --> S3[3. Compare with typed submission]
  S3 --> S4[4. Duplicates<br/>hash, structured key, text similarity]
  S4 --> S5[5. Date checks]
  S5 --> S6[6. Amount rules<br/>Table 1.4, exemptions, part payments]
  S6 --> S7[7. Review-priority flags]
  S7 --> S8[8. Letter protection check]
  S8 --> S9[9. Bank confirmation<br/>seal check / SimBank status / manual reply]
  S9 --> S10[10. Reviewer decision<br/>maker + checker]
```

---

## Data flow: new FDR submission to confirmation

```mermaid
sequenceDiagram
  actor I as Institution
  participant W as Web
  participant A as API
  participant J as Worker
  participant B as SimBank

  I->>W: Fill form + upload FDR, letter, affidavit
  W->>A: POST /instruments (typed fields) + POST /documents
  A->>A: Encrypt file to vault, SHA-256, audit log
  A->>J: Queue extraction job
  J->>J: Text layer or OCR, parse fields
  J->>B: GET /certificate/{cert_id} (from QR)
  B-->>J: Sealed certificate (Ed25519 signed)
  J->>J: Verify signature, compare OCR fields with seal
  J->>A: Write field extracts, checks, flags
  A-->>W: Case ready for review
  W->>A: Officer accepts (reason), checker approves
  A->>A: Audit log entry, lifecycle = active
```

---

## Instrument lifecycle

```mermaid
stateDiagram-v2
  [*] --> Active: accepted
  Active --> Expiring: inside alert window
  Expiring --> Matured: maturity date
  Expiring --> Renewed: renewal linked
  Renewed --> Active: new instrument in chain
  Matured --> ReleaseRequested: institution request
  Active --> ReleaseRequested: request with reason
  ReleaseRequested --> Cleared: all clearances recorded
  Cleared --> Released: NOC or sanction + bank acknowledgement
  Released --> Closed
  Closed --> [*]
```

## Release workflow

```mermaid
flowchart LR
  R[Release request<br/>4 documents] --> P[Pre-checks<br/>matured, docs, Affidavit-6, penalty]
  P --> C1[PGRC]
  P --> C2[Vigilance]
  P --> C3[Grant bureaus]
  P -.embezzlement flag.-> C4[External NOC upload]
  C1 & C2 & C3 & C4 --> N[NOC or sanction step opens]
  N --> AP[Second approver<br/>not the preparer]
  AP --> SI[Signed instruction to SimBank]
  SI -->|signed ack| CL[Case closed]
  SI -->|signed refusal| HOLD[Case stays open with reason]
```

---

## Docs

| File | What it covers |
|---|---|
| `docs/PLAN.md` | Scope, handbook facts, rules, data model, demo, build order. Read first. |
| `docs/ARCHITECTURE.md` | Services, repo layout, storage, security, trust boundaries, scale limits |
| `docs/FRONTEND.md` | Web stack, tokens, components, screens, routing, state, tests |
| `docs/BACKEND.md` | API layers, SQLite setup, auth, jobs, crypto, endpoints, tests |
| `docs/PIPELINE.md` | Document pipeline stage by stage, OCR research and choice, CI pipeline |

## Run

### Quick start (Windows PowerShell)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+ on PATH.

```
.\setup.ps1     # once: uv sync, npm install, .env files with fresh secrets, migrations, seed data
.\launch.ps1    # every time: SimBank, API, worker and web, each in its own window
```

`setup.ps1` is safe to re-run. It keeps existing `.env` files and prints the synthetic users' password on first seed. It applies migrations, so skip it and use the manual steps below if you want to apply them yourself. Close a window to stop that part.

If PowerShell blocks the scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

| Part | URL |
|---|---|
| Web | http://localhost:5173 |
| API | http://localhost:8000/docs |
| SimBank | http://localhost:8001/docs |

### Manual

```
uv sync --all-packages --all-groups          # once, from the repo root

# API: copy services/api/.env.example to .env, fill VAULT_KEY and JWT_SECRET
cd services/api
uv run alembic upgrade head                  # you apply migrations yourself
uv run python -m app.seed                    # synthetic users + institutions (prints password)
uv run uvicorn app.main:app --port 8000
uv run python -m app.jobs.worker             # second terminal

# SimBank (start before seeding so its key gets registered)
cd services/simbank
uv run alembic upgrade head
uv run uvicorn app.main:app --port 8001

# Checks (run inside each of packages/sealing, services/api, services/simbank)
uv run ruff check . && uv run mypy . && uv run pytest -q    # -m "not ocr" skips the OCR test
```

All sample data is synthetic and watermarked. SimBank is a simulator, not a real bank.

# FDR Setu

A portal for AICTE to keep track of the security deposits that technical institutions place with it, from the day a deposit is submitted to the day it is released back.

Built for SIH 2026, problem statement SIH26265. All institutions, deposits and the bank in this repo are sample data.

---

## What it does

Institutions put money aside as a security deposit, usually as a fixed deposit (FDR) at a bank with a lien to AICTE, or as an online payment. FDR Setu:

1. Lets the institution submit the deposit and upload its documents.
2. Reads the documents and checks them against the AICTE handbook rules: right amount, right dates, lien in AICTE's name, bank letter has the needed protections.
3. Confirms the deposit with the bank.
4. Lets AICTE staff review, accept or send back each deposit.
5. Reminds everyone before a deposit matures, and handles renewals.
6. Runs the release: clearances from other AICTE units, a release order, final approval, and the instruction to the bank.

## Who uses it

| Person | What they see |
|---|---|
| Institution | **My deposits**, **Add a deposit**, **Release a deposit** |
| Scrutiny officer / approver | **Home**, **Review queue**, **All deposits**, **Maturing soon**, **Releases** |
| Admin | Everything staff see, plus **Settings** and **Rules** |

Each person only sees pages they can use. There are no "access restricted" screens.

---

## How it is put together

```
apps/web/          The website (React). See apps/web/README.md.
services/api/      The server. Stores deposits, reads documents, runs checks and reminders.
services/simbank/  A pretend bank used for demos and tests. The server hosts it, so it needs no setup of its own.
packages/sealing/  Small shared library for signing and checking bank documents.
docs/              Deeper documentation (listed below).
```

Only two things run: the **server** and the **website**. Background work (reading documents, daily reminders, talking to the bank) happens inside the server.

---

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+.

```
.\setup.ps1     # once: installs everything, creates settings files, sample data
.\launch.ps1    # every time: starts the server and the website
```

Then open http://localhost:5173 and pick one of the demo accounts on the sign-in page. `setup.ps1` prints the demo password the first time.

`setup.ps1` is safe to re-run. It also applies database migrations; if you prefer to apply them yourself, follow the manual steps below instead. If PowerShell blocks the scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

### Manual steps

```
uv sync --all-packages --all-groups              # once, from the repo root

cd services/api                                  # copy .env.example to .env and fill VAULT_KEY and JWT_SECRET
uv run alembic upgrade head                      # apply migrations yourself
cd ../simbank && uv run alembic upgrade head     # the pretend bank's own database
cd ../api && uv run uvicorn app.main:app --port 8000
uv run python -m app.seed                        # second terminal, while the server is running

cd apps/web && npm install && npm run dev
```

### Checks before you push

```
uv run ruff check . && uv run ruff format --check .          # repo root
cd services/api && uv run mypy app && uv run pytest -q -m "not ocr"
cd services/simbank && uv run mypy simbank && uv run pytest -q
cd apps/web && npm run lint && npx tsc -p tsconfig.app.json --noEmit && npx vitest run
```

CI runs the same checks on every pull request.

---

## Docs

| File | Read it when |
|---|---|
| `apps/web/README.md` | You are changing the website. Start here. |
| `docs/frontend/README.md` | You want the list of screens and what each one is for. |
| `docs/BACKEND.md` | You are changing the server. |
| `docs/PIPELINE.md` | You are changing how documents are read and checked. |
| `docs/ARCHITECTURE.md` | You want the big picture: storage, security, limits. |
| `docs/PLAN.md` | You want the handbook rules and the original scope. |
| `docs/SIMPLIFICATION_PLAN.md` | You want to know why the app looks the way it does now. |

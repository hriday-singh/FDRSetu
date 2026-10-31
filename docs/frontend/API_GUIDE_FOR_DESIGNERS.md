# API guide for frontend designers

This guide covers what the FDR Setu API returns and what each screen has to design for. Field-level detail for every endpoint and schema is in [API_REFERENCE.md](API_REFERENCE.md), which is generated from `services/api/openapi.json`. How these states are shown (labels, colours, dates) is in `apps/web/README.md`; the screen list is in [README.md](README.md).

## Run it locally

```
.\setup.ps1     # once: dependencies, .env files, migrations, synthetic seed data
.\launch.ps1    # API :8000 (includes background jobs and SimBank), web :5173
```

- Web app: http://localhost:5173. Use the quick role buttons on the login screen.
- Live API explorer: http://localhost:8000/docs. Use it to try any call and see real payloads.
- The web app must run on port 5173. The API only accepts browser calls from `WEB_ORIGIN` in `services/api/.env`.

Seed accounts (synthetic): `institution@`, `scrutiny@`, `approver@` and `pgrc@fdrsetu.test`. The seed step prints their password.

## Roles: who sees what

Every signed-in user has one role. Design each screen for the roles that can reach it, and hide actions a role cannot take. Don't just disable them; the API returns `403` anyway.

| Role | Does | Can act on |
|---|---|---|
| `institution` | Submits deposits, renewals and release requests for its own institution | create instrument/application, upload documents, request release, ack alerts |
| `scrutiny` | Reviews cases, corrects OCR fields, runs seal checks, contacts banks | case decision, field correction, re-run checks, confirmations, release prechecks |
| `approver` | Second check on scrutiny decisions and releases | approve case, approve/send release, view lab results |
| `clearance` | Bureau sign-off on releases (PGRC, vigilance, grant bureau) | release clearances |
| `approval_bureau`, `council` | Issue the release order / NOC | release order |
| `admin` | Keys, users, settings, bank contacts, synthetic test lab | all admin endpoints, lab run |
| `auditor` | Read-only oversight | trusted keys, users, lab results (read) |

"Staff" in the reference means every role except `institution`. Case screens and queues are staff-only. Institution users only ever see their own institution's records; the API filters this, so no extra UI is needed.

## Status vocabularies and how to show them

Every status below is a fixed enum. Render it as a `StatusPill` using the spec's muted pastel tokens. The tone column says which token family to use. Show labels in sentence case with underscores replaced, e.g. `awaiting_clearances` becomes "Awaiting clearances".

**Instrument lifecycle** (`lifecycle_status`)

| Value | Tone |
|---|---|
| `active` | success |
| `expiring` | warning |
| `matured` | warning |
| `renewed` | info |
| `release_requested` | info |
| `cleared` | info |
| `released` | neutral |
| `closed` | neutral |

**Bank confirmation** (`confirmation_status`)

| Value | Tone |
|---|---|
| `unconfirmed` | neutral |
| `seal_valid` | success |
| `confirmed_simulator` | simbank tokens. Must stay visibly distinct from real-bank confirmation. |
| `confirmed_manual` | success |
| `discrepancy` | error |

**Scrutiny decision** (`decision_status`)

| Value | Tone |
|---|---|
| `undecided` | neutral |
| `accepted` | success |
| `returned` | warning |
| `rejected` | error |

The officer's action (`Decision`) is one of `accept`, `return`, `hold`, `refer`, `reject`. Every one of them needs a reason, collected through `ReasonModal`.

**Document processing** (`processing_status`)

| Value | Tone / treatment |
|---|---|
| `uploaded` | neutral |
| `extracting` | neutral, with progress (`DocumentScanLoader`) |
| `needs_correction` | warning |
| `ready_for_review` | info |

**Release case** (`ReleaseStatus`)

| Value | Tone |
|---|---|
| `requested` | info |
| `awaiting_clearances` | info |
| `awaiting_order` | info |
| `awaiting_approval` | info |
| `sending` | info |
| `blocked` | warning |
| `approved` | success |
| `closed` | neutral |
| `refused` | error |

**Severity** (alerts, checks, priority)

| Value | Tone |
|---|---|
| `info` | neutral |
| `low` | neutral |
| `medium` | warning |
| `high` | error |
| `critical` | error, shown with the word, never colour alone |

**Alert status**: `open`, `acked` or `resolved`. **Clearance outcome**: `cleared` or `objection`. **Rule status**: `confirmed`, `pending` or `retired`. **Payment route**: `online_payment`, `legacy_fdr` or `rpgf`.

## Formatting rules for API data

| Data | Arrives as | Show as |
|---|---|---|
| Money (`principal`, `maturity_value`, `lien_amount`, penalties) | integer **paise** | rupees with Indian grouping, mono tabular: `₹ 35,00,000` (`RupeeInput`, `font-mono-numbers`) |
| Dates (`issue_date`, `maturity_date`, `due_date`) | ISO `YYYY-MM-DD` | `14 Apr 2034` in mono; tenure progress via `TenureIndicator` |
| Timestamps (`created_at`, `acked_at`) | ISO datetime, UTC | local date and time; relative ("2 h ago") only in timelines |
| OCR confidence (`confidence`) | 0–1 (older rows may be 0–100) | percent; below 85% gets the amber "low confidence" outline |
| OCR box (`box`) | `[x, y, w, h]` in PDF points on `page` | overlay on the page image (`EvidenceCanvas`) |
| Identifiers (IFSC, certificate no., hashes, `request_id`) | string | mono, copyable, never wrapped mid-token |
| Review priority (`review_priority`, `priority_reasons[]`) | severity-style string plus reasons | the pill, plus the reasons as a list in the case header |

## Lists, filters and pagination

Every list endpoint returns the same page shape:

```json
{ "items": [ ... ], "total": 128, "limit": 50, "offset": 0 }
```

- `limit` is 1–100 (default 50). Use `offset` to page. Design a pager that shows "1–50 of 128", not infinite scroll.
- `GET /instruments` filters on: `institution_id`, `application_id`, `bank`, `number`, `route`, `lifecycle_status`, `processing_status`, `confirmation_status`, `decision_status`, `min_principal`/`max_principal` (paise) and `maturity_from`/`maturity_to`. Each filter is a candidate filter chip.
- `GET /alerts` filters on `status`, `severity` and `kind`. `GET /release` filters on `status`.
- Work queues: `GET /queues/{name}`, where `name` is one of `needs_correction`, `needs_review`, `awaiting_approval`, `awaiting_bank_reply`, `awaiting_clearance`, `awaiting_order` or `release_approval`. Any other name returns `404 NOT_FOUND`, so the queue tabs must use exactly these names.

## Screens and the calls behind them

| Screen | Reads | Writes |
|---|---|---|
| Login | — | `POST /auth/login`, then `GET /auth/me` |
| Home / My deposits | `GET /dashboard/counts` (per lifecycle status, plus `pending`, `in_review`, `returned`, `discrepancy`, `open_alerts`), `GET /instruments`, `GET /alerts?status=open` | — |
| Review queue | `GET /queues/{name}` | — |
| All deposits | `GET /instruments` (filters above) | — |
| Deposit case (staff) | `GET /cases/{id}`: instrument, documents, OCR fields, rule checks, seal checks, letter clauses, notes, decisions, confirmations, alerts. Also `GET /cases/{id}/timeline` and `GET /documents/{id}/pages/{n}.png` | `POST /cases/{id}/decision`, `/approve`, `/notes`, `/fields/{field}/correct`, `/checks`; `POST /instruments/{id}/seal-check` |
| Bank confirmation | `GET /confirmations/{id}/pdf` | `POST /instruments/{id}/confirmation-request`, `/confirmation-reply`, `/bank-status` |
| Institution (staff) | `GET /institutions/{id}`, `GET /applications?institution_id=`, `GET /instruments?institution_id=` | — |
| Add a deposit | — | `POST /instruments`, then `POST /documents` (multipart) per file |
| One deposit (institution) | `GET /instruments/{id}`, `GET /alerts?instrument_id=&status=open` | — |
| Renewal | `GET /instruments/{id}/chain` | `POST /instruments/{id}/renewal` |
| Maturing soon | `GET /instruments?maturity_from=&maturity_to=`, `GET /alerts` | `POST /alerts/{id}/ack` |
| Release a deposit | `GET /instruments` | `POST /release`, then `POST /documents` for the four documents |
| Releases | `GET /release`, `GET /release/{id}` | `/prechecks`, `/clearances`, `/order`, `/approve`, `/send` |
| Rules | `GET /rules`, `GET /rules/{id}` | `POST /rules/{id}/status` (admin) |
| Settings | `GET /admin/trusted-keys`, `/users`, `/settings`, `/bank-contacts` | the matching POST/PUT calls |
| Test lab | `GET /lab/results` | `POST /lab/run` |
| Exports | `GET /reports/{name}?format=csv\|pdf`, where `name` is `instruments`, `alerts`, `matured_unclaimed` or `releases` | — |

A document upload returns `{ document, duplicate_of }`. When `duplicate_of` is set, the same file was already uploaded, and the screen should say so rather than show a second copy.

## States every screen needs

Design each of these, not only the happy path:

1. **Loading**: skeletons that match the final layout. Avoid spinners alone on data screens.
2. **Empty**: one line that says what is missing and, where the role allows it, the action that fills it.
3. **Error**: every error comes in one envelope:

   ```json
   { "error": { "code": "FORBIDDEN", "message": "Not allowed for this role", "details": {}, "request_id": "a1b2c3" } }
   ```

   | Status / `code` | Show |
   |---|---|
   | `401 UNAUTHORIZED` | The app first refreshes silently. If that fails, send the user to login, with no error banner. |
   | `403 FORBIDDEN` | "You don't have access to this." The action shouldn't have been visible in the first place. |
   | `404 NOT_FOUND` | A not-found panel with a way back. |
   | `422 VALIDATION_ERROR` | Inline under each field. `details.fields[]` gives `{loc, msg}`, and the last item of `loc` is the field name. |
   | `429 RATE_LIMITED` | "Too many requests, try again in a moment." Disable the button briefly. |
   | `500 INTERNAL` | A generic failure with the `request_id` shown in mono so support can trace it. |

4. **Partial / async**: document extraction and SimBank replies happen in the background. Show `extracting` and "awaiting bank reply" as live states, not errors.

## Keeping this current

After any API change, regenerate the spec and reference from `services/api`:

```
uv run python -c "import json; from app.main import app; json.dump(app.openapi(), open('openapi.json','w'), indent=2)"
uv run python tools/openapi_to_md.py openapi.json ../../docs/frontend/API_REFERENCE.md
```

Then update the status tables above if an enum changed.

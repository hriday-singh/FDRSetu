# Screens

What each page is for, who can open it, and where its code lives. Rules for writing frontend code are in `apps/web/README.md`.

## Institution

| Page | Address | What it is for | Code |
|---|---|---|---|
| My deposits | `/` | Totals (held, active, being checked, needs your action) and every deposit with its status and maturity date | `features/dashboard/DashboardView.tsx` |
| Add a deposit | `/submit` | First asks "Do you already have an FDR from the bank?", then asks only for what that kind of deposit needs and the documents | `features/submit/AddDepositView.tsx` |
| One deposit | `/deposits/:id` | Facts about the deposit, anything that needs attention, and buttons to renew or release | `features/deposits/DepositView.tsx` |
| Renew or replace | `/submit/renewal/:id` | Add the new FDR that replaces a maturing one | `features/submit/SubmitRenewalView.tsx` |
| Release a deposit | `/release/new` | Choose the deposit, attach four documents, confirm the declaration | `features/release/ReleaseNewView.tsx` |

## AICTE staff

| Page | Address | What it is for | Code |
|---|---|---|---|
| Home | `/` | Counts that link to the work (waiting for review, maturing soon, bank mismatches, releases), alerts, latest deposits | `features/dashboard/DashboardView.tsx` |
| Review queue | `/queues/:queue` | Work waiting at each step: ready for review, needs correction, waiting for approval, waiting for the bank, release steps | `features/queues/QueuesView.tsx` |
| Deposit case | `/cases/:id` | The documents beside what was read from them, rule checks, bank letter and certificate results, history, and accept / send back | `features/cases/CaseScrutinyView.tsx` |
| All deposits | `/instruments` | Search and filter every deposit; "Bank mismatch" filter for deposits the bank did not confirm | `features/instruments/InstrumentsView.tsx` |
| Maturing soon | `/calendar` | Deposits maturing in the next 90 days, soonest first | `features/calendar/CalendarView.tsx` |
| Releases | `/release-desk` | Each release request: checks, clearances, release order, approval and sending to the bank | `features/release/ReleaseDeskView.tsx` |
| Institution | `/institutions/:id` | One institution and its deposits | `features/institutions/InstitutionProfileView.tsx` |

## Admin only

| Page | Address | What it is for | Code |
|---|---|---|---|
| Settings | `/admin` | Reminder timings, bank contacts, bank signing keys | `features/admin/AdminConsoleView.tsx` |
| Rules | `/rules` | The handbook rules, plus a deposit amount calculator | `features/rules/RulesExplorerView.tsx` |
| Test lab | `/test-lab` | Runs the sample deposits through every check. Linked from Settings. | `features/lab/TestLabView.tsx` |

## Status words

Every status shown on screen comes from `src/lib/labels.ts`. The ones people see most:

| Shown as | Colour | Meaning |
|---|---|---|
| Reading documents | Blue | Just submitted; the server is reading the documents |
| Awaiting review | Amber | Waiting for an AICTE officer |
| Needs correction / Sent back | Amber | Something must be fixed |
| Active | Green | Accepted and held by AICTE |
| Maturing soon | Amber | Inside the reminder window before maturity |
| Matured | Red | Maturity date has passed and nothing has been done yet |
| Release requested | Blue | The institution asked for the deposit back |
| Released | Green | Done |
| Bank mismatch | Red | The bank's records disagree with the submission |

Older, more detailed design specs are in `docs/archive/frontend-specs-v1/`. They are out of date.

Other files here: `API_GUIDE_FOR_DESIGNERS.md` (which endpoint each screen calls) and `API_REFERENCE.md` (generated list of every endpoint).

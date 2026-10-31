# FDR Setu website

React + TypeScript, built with Vite and Tailwind.

```
npm install
npm run dev        # http://localhost:5173, talks to the server on http://localhost:8000
npm run lint
npx tsc -p tsconfig.app.json --noEmit
npx vitest run
```

---

## Where things live

```
src/
  router.tsx               Every page and which roles may open it
  components/layout/       Sidebar, header, sign-in guard, role guard
  components/ui/           Shared building blocks (see below)
  features/<area>/         One folder per area: dashboard, deposits, submit, cases, queues,
                           instruments, calendar, release, institutions, admin, rules, lab
  lib/labels.ts            Plain-English words and colours for every status the server sends
  lib/utils.ts             Money and date formatting
  styles/tokens.css        All colours, sizes and radii
  test/                    Unit tests (Vitest)
```

## Rules for contributors

These keep the app simple and consistent. Please follow them.

**Never show a raw code.** The server sends codes like `release_requested` or `maturity_30d`. Show them with `label(code)` from `lib/labels.ts`, or with `<StatusPill status={code} />`. If you add a new code on the server, add its words to `labels.ts`; a test fails if any status in the API is missing.

**One status per deposit.** Use `depositStatus(deposit)` from `lib/labels.ts`. A deposit has no lifecycle status until it is accepted, so never fall back to "active".

**Dates are written out.** Use `formatDate(iso)` for "30 October 2026" and `relativeDays(iso)` for "in 12 days". Never print an ISO date.

**Colours have one meaning each.** Green: fine. Amber: needs attention soon. Red: a problem. Blue: in progress. Grey: done or neutral. `StatusPill` picks the colour from `labels.ts`. Never write a hex value or a Tailwind palette colour (`emerald-600`) in a component; add a token to `styles/tokens.css` if you truly need a new one.

**Reuse the shared pieces.**

| Need | Use |
|---|---|
| Dropdown | `components/ui/SearchableSelect` (never a plain `<select>`) |
| Date | `components/ui/DateSelector` |
| Rupee amount | `components/ui/RupeeInput` |
| Label + input, file upload | `components/ui/FormField` (`Field`, `FileField`, `inputClass`) |
| Status badge | `components/ui/StatusPill` |
| Card | `components/ui/Card` |
| Confirm with a reason | `components/ui/ReasonModal` |
| List of deposits | `features/deposits/DepositTable` |

**Only link to pages the person can open.** Pages are guarded by role in `router.tsx`; a person who opens a page they cannot use is sent home. Institutions open a deposit at `/deposits/:id`; staff open it at `/cases/:id`.

**Write for the person using it, not for developers.** No ports, server names, file names, key types, clause numbers in body text, or internal IDs like "Officer #3". Say what happened and what to do next.

**Upload real files.** Forms use `FileField` and `api.uploadDocument`. Never fake an upload or a "verified" badge.

# Frontend

The FDR Setu web app. React, TypeScript, Vite. Light mode only, built so dark mode can be added later.

---

## 1. Stack

| Need | Choice | Why |
|---|---|---|
| Framework | React 18 + TypeScript (strict) + Vite | Fixed by PLAN.md. Fast dev server, simple build. |
| Routing | React Router (data router) | Route-level `lazy()` for code splitting |
| Server state | TanStack Query | Caching, retries, pagination, invalidation after mutations |
| Client state | React Context | Session (user, role, access token) only. Nothing else needs global state. |
| API client | `openapi-typescript` + `openapi-fetch` | Types generated from FastAPI's OpenAPI spec. No hand-written API types. |
| Styling | Tailwind CSS reading CSS variables | All values from one token file |
| Primitives | Radix UI (Dialog, Popover, DropdownMenu, Tabs, Tooltip, Toast, Select, Checkbox) | Accessible behaviour, our styling (shadcn pattern) |
| Tables | TanStack Table | Queues and registers with server-side sort, filter, pagination |
| Forms | React Hook Form + Zod | Validation before submit; server stays the final check |
| PDF viewer | `pdfjs-dist` | Render pages to canvas, draw field boxes on top |
| Icons | `lucide-react` | Tree-shaken |
| Tests | Vitest + React Testing Library + MSW | MSW mocks the API at the network layer |
| Lint | ESLint + Prettier + `tsc --noEmit` | Part of done |

Left out on purpose

- No chart library. Dashboard counts are tiles; maturity-by-month is a CSS bar list. Add Recharts if a report needs real charts.
- No date picker library. Native `<input type="date">`. Format with `Intl.DateTimeFormat("en-IN")`.
- No virtualised lists. Every list is server-paginated (50 rows). Add TanStack Virtual only if a screen must show thousands of rows at once.
- No Redux or Zustand.
- No i18n for now. English UI; Hindi text inside documents is handled by OCR, not the UI.

---

## 2. Design tokens

One file: `src/styles/tokens.css`. Tailwind config maps every utility to these variables. Components never use raw hex or px.

```css
:root {
  /* colour, semantic */
  --bg: ...; --fg: ...; --muted: ...; --muted-fg: ...; --border: ...;
  --primary: ...; --primary-fg: ...;
  --success: ...; --warning: ...; --danger: ...; --info: ...;

  /* status colours, one per meaning, reused everywhere */
  --status-unconfirmed: ...; --status-confirmed: ...; --status-discrepancy: ...;
  --priority-low: ...; --priority-medium: ...; --priority-high: ...; --priority-critical: ...;
  --simulated: ...;            /* SimBank banner and badges */

  /* type, space, radius, shadow */
  --font-sans: ...; --font-mono: ...;
  --text-xs ... --text-2xl;
  --space-1 ... --space-12;
  --radius-sm; --radius-md; --radius-lg; --radius-full;
  --shadow-sm; --shadow-md;
  --focus-ring: ...;
}
```

Rules

- One primary colour, neutrals, status colours. Every foreground/background pair checked for WCAG AA once, in the token file.
- Rounded corners everywhere via the radius scale.
- Motion: `transition` on `opacity` and `transform` only, 150 to 200 ms. Respect `prefers-reduced-motion`.
- Amounts and instrument numbers in `--font-mono` with tabular figures, so columns line up.

---

## 3. Shared components (`src/components/ui/`)

Built once, reused everywhere.

- Button, Input, Select, Checkbox, Textarea, FileDrop (native input + drag area)
- Dialog, Drawer, Popover, Tooltip, Toast, Tabs
- DataTable (TanStack Table wrapper with pagination, sort, filter, empty and error states)
- StatusBadge (one component for all five status tracks: processing, screening, bank confirmation, decision, lifecycle)
- PriorityBadge (Low, Medium, High, Critical, always with the reason list on hover or expand)
- Money (paise in, `₹ 15,00,000` out, Indian grouping)
- DateText (ISO in, `31 Oct 2026` out, with days-to-maturity when asked)
- RuleCitation (edition, clause, page, inputs, arithmetic; opens the rules explorer)
- SimulatedBanner (fixed text: "SIMULATED BANK for demonstration")
- EvidenceViewer (see section 5)
- ReasonDialog (every decision asks for a reason; used by accept, return, reject, correct, approve)
- EmptyState, ErrorState, Skeleton

---

## 4. Screens

Follows PLAN.md section 10. Each route lazy-loaded.

| Route | Role | Main content |
|---|---|---|
| `/login` | all | Login form |
| `/` | all | Role home: my queue, counts, alerts |
| `/submit/online` | institution | New deposit evidence (online payment) |
| `/submit/legacy` | institution | Legacy FDR or RPGF record |
| `/submit/renewal/:id` | institution | Renewal or replacement linked to original |
| `/release/new` | institution | Release request with four documents and declarations |
| `/queues/:queue` | officers | needs-correction, needs-review, awaiting-bank, awaiting-clearance |
| `/cases/:id` | officers, auditor | Case page (section 5) |
| `/instruments` | officers, auditor | Search and filter: institution, bank, amount, status, date |
| `/institutions/:id` | officers, auditor | All instruments, chain, coverage timeline |
| `/calendar` | officers | Maturity calendar and alert centre |
| `/release-desk` | officers, clearance units | Release cases, clearances, NOC or sanction |
| `/dashboard` | officers, admin | Active, expiring, matured, renewed, released, pending |
| `/reports` | officers, admin | CSV and PDF exports |
| `/rules` | all signed in | Rules explorer: clause behind every rule, version, status |
| `/admin/*` | admin | Rule versions, alert settings, thresholds, trusted keys, bank contacts, users |
| `/test-lab` | admin | Passed X of Y per check, synthetic label |

Institution users see only their own institution. The API enforces this; the UI just hides what they cannot reach.

---

## 5. Case page

The screen officers live in. Two panes on desktop, stacked tabs on mobile.

```
+--------------------------------------+-------------------------------+
| EvidenceViewer                       | Tabs                          |
|  page canvas (pdf.js or image)       |  Fields: typed | extracted |  |
|  field boxes drawn from bbox         |          confidence | fix     |
|  click field -> scroll + highlight   |  Checks + flags (with reasons)|
|  page thumbnails                     |  Letter clauses (quoted text) |
|                                      |  Seal + bank confirmation     |
|                                      |  Timeline + audit             |
|                                      |  Notes + decision             |
+--------------------------------------+-------------------------------+
```

- Field boxes come from `field_extract.box` (page, x, y, w, h in PDF points). The viewer scales them to the canvas.
- Low-confidence critical fields show first, in warning colour, with a Fix button that opens ReasonDialog. Original and corrected value both stay visible.
- Seal and bank status always show their source label: "(simulator)" or "(manual)". Unconfirmed is the default and looks neutral, not green.
- Decision buttons are disabled with a visible reason when a rule blocks them (for example "second approver required").

---

## 6. Data and session

- Access token lives in Context memory. On load or 401, call `/auth/refresh` (cookie) once, then retry. Never in localStorage.
- Query keys mirror API paths: `["cases", id]`, `["instruments", filters]`.
- Mutations invalidate the matching keys. No optimistic updates on decisions or money fields; show the server result.
- Uploads use `XMLHttpRequest` progress or `fetch` with a progress wrapper; after upload, poll the case (`refetchInterval` while processing status is `extracting`).
- File downloads come from the API with the auth header, turned into a blob URL, revoked after use.

---

## 7. Responsive and accessible

- Mobile first. Breakpoints from tokens. Checked at 375 px and 1280 px before a screen is done.
- Tables collapse to stacked cards below the `md` breakpoint.
- Touch targets at least 44 px.
- Semantic HTML, labelled inputs, focus rings from `--focus-ring`, keyboard path through every form and dialog (Radix handles focus traps).
- Status is never colour alone: badge text always says the state.

---

## 8. Folder layout

```
apps/web/
  src/
    main.tsx, App.tsx, router.tsx
    styles/tokens.css, styles/global.css
    api/schema.d.ts          generated by openapi-typescript
    api/client.ts            openapi-fetch instance + auth refresh
    auth/SessionContext.tsx
    components/ui/           shared primitives (section 3)
    features/                one folder per area: submit, cases, queues, release, calendar,
                             dashboard, reports, rules, admin, test-lab
    lib/format.ts            money, dates, numbers
  tests/ or *.test.tsx next to the file
```

Regenerate API types with `npm run gen:api` (reads `http://localhost:8000/openapi.json`).

---

## 9. Tests

- Unit: formatters (paise to rupees, Indian grouping, dates), status mapping, form schemas.
- Component: DataTable states, ReasonDialog requires a reason, case page shows "(simulator)" labels, decision buttons blocked when rules say so, EvidenceViewer scales boxes correctly.
- Session: refresh on 401, logout clears memory.
- No Playwright until asked.

# Autonomous Playwright UI & Design Taste Audit Loop

Execute this autonomous Playwright audit loop against the local development server running on `http://localhost:5173`.

---

## 1. Mission & Design Philosophy

You are acting as a Principal Frontend Architect and Design Systems Lead with exacting visual standards. Your objective is to conduct an automated, iterative inspection and remediation loop across all routes of FDR Setu, the AICTE Security Deposit and Bank Guarantee Portal.

You must evaluate whether the interface is clean, disciplined, and self-explanatory. Reject generic enterprise conventions, unstyled tables, default system controls, and raw uninformative data strings.

---

## 2. Iterative Three-Cycle Audit and Fix Protocol

You must execute the audit in an iterative three-cycle loop: **Audit -> Fix -> Audit -> Fix -> Audit -> Fix**.

You must record findings into [`docs/frontend/AUDIT_RESULTS.md`](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/AUDIT_RESULTS.md) after each inspection, immediately apply code fixes across target source files, and then re-audit.

```
Cycle 1: Baseline Structural & Taste Audit
  └── 1. Inspect all 9 views via Playwright
  └── 2. Log baseline defects to docs/frontend/AUDIT_RESULTS.md
  └── 3. Implement code fixes across source files

Cycle 2: Dynamic State & Interaction Audit
  └── 1. Re-inspect interactions, modals, animations, and loaders
  └── 2. Log second-pass observations to docs/frontend/AUDIT_RESULTS.md
  └── 3. Implement secondary refinements across source files

Cycle 3: Zero-Defect Polish & Production Hardening
  └── 1. Execute complete pass across all routes and personas
  └── 2. Record final score and verification matrix in docs/frontend/AUDIT_RESULTS.md
  └── 3. Run npm run lint and npm run build to verify zero errors
```

---

## 3. Core Taste Directives

### Directives Checklist
1. **Rejection of Raw Uninformative Dates**:
   - Every deposit instrument represents a statutory multi-year commitment under AICTE Approval Process Handbook Clause 1.12. Showing a plain date string such as `14 Apr 2034` or `2034-04-14` is a critical design defect because it does not communicate elapsed holding duration, remaining time, or proximity to maturity.
   - Every date display must utilize `TenureIndicator`.
   - Visual components must show the exact calendar date, a visual micro-progress bar indicating elapsed tenure (such as `2.5 / 10 Years`), the remaining time badge (such as `7.5 Years Remaining` or `12 Days Left`), and statutory status alerts (`ACTIVE`, `EXPIRING_SOON`, `MATURED`).

2. **Document Pipeline Scanner**:
   - When uploading fixed deposit receipts on `/submit/online`, the system must not display a bare spinner or generic progress bar.
   - The interface must trigger the bespoke `DocumentScanLoader` component.
   - The loader must display an active laser beam animation scanning the document preview.
   - It must sequentially execute and verify each of the five pipeline stages:
     1. Document Ingestion and Hash Registration (SHA-256)
     2. Vector PDF Text Layer Extraction (PyMuPDF)
     3. Optical Character Recognition (RapidOCR)
     4. Statutory Clause Arithmetic Proof (APH Table 1.4)
     5. Cryptographic Seal Verification (SimBank Ed25519)
   - Upon completion, it must seamlessly navigate to the generated case scrutiny view.

3. **Authentic Multi-Role Authentication**:
   - Role switching must not occur via an ad-hoc dropdown inside the operational header.
   - Users authenticate through `/login` by selecting one of four distinct personas:
     - Institution Representative: Submits deposits and views institutional holdings.
     - Scrutiny Officer: Maker role who analyzes OCR extractions and validates bounding boxes.
     - Approving Authority: Checker role who conducts final verification and authorizes releases.
     - Bureau Administrator: Oversees portal health, rule sets, and synthetic testing.
   - The top navigation bar must reflect the active user identity with an avatar pill and role badge.
   - A "Sign Out" action must terminate the session and redirect back to `/login`.

4. **Minimalist Interface Discipline**:
   - **Background**: Soft warm off-white canvas (`#FBFBFA` / `#FFFFFF`).
   - **Dividers**: Crisp 1-pixel structural borders (`#EAEAEA`).
   - **Typography**: Clear hierarchy with 13px secondary text, 14px body copy, and monospace tabular numbers for currency and dates.
   - **Copy**: No walls of text, no promotional AI prose, and no verbose tutorials. The interface must be self-explanatory.
   - **Components**: Bespoke primitives (`RupeeInput`, `DateSelector`, `TimeSelector`, `SearchableSelect`, `EvidenceCanvas`, `ReasonModal`) must be used exclusively.

---

## 4. Playwright Execution Configuration

- **Target URL**: `http://localhost:5173`
- **Viewport**: Desktop only (`width: 1440, height: 900`). Do not test mobile viewports.
- **Browser**: Chromium headless or headed mode.
- **Console Monitoring**: Attach listeners for `page.on('console')` and `page.on('pageerror')`. Flag any error or unhandled promise rejection.
- **Network Monitoring**: Ensure all client mock endpoints respond with status code 200 within 400 milliseconds.

---

## 5. Systematic Inspection Script

### Step 1: Authentication and Persona Selection (`/login`)
1. Navigate to `http://localhost:5173/login`.
2. Inspect the split card layout. Verify the two columns: "AICTE Official Portal" and "Institution Portal".
3. Click "Sign in as Scrutiny Officer".
4. Confirm navigation to `/`.
5. Inspect the top bar: verify that "Officer R. Sharma | SCRUTINY_OFFICER" is displayed alongside the persistent SimBank status badge.
6. Click "Sign Out". Confirm navigation returns to `/login`.
7. Click "Sign in as Institution User". Confirm navigation to `/` renders the institution-specific workspace.

### Step 2: Online Deposit Submission and Document Scanner (`/submit/online`)
1. While authenticated as "Institution User", navigate to `/submit/online`.
2. Test statutory Table 1.4 calculations:
   - Select program "Engineering and Technology (UG)" with "Owned Land". Verify required deposit calculates to ₹ 35,00,000.
   - Change land tenure to "Leased Land or Building (2.0x Statutory Multiplier)". Verify required deposit immediately doubles to ₹ 70,00,000.
3. Test `RupeeInput`:
   - Enter `7000000`. Confirm real-time currency formatting (`₹ 70,00,000`) and Indian numbering denomination text ("Rupees Seventy Lakh Only").
4. Upload documents:
   - Click both upload zones ("Payment Bank Receipt" and "Affidavit-3"). Confirm green verification checkmarks appear.
5. Click "Register Deposit Record":
   - **Essential Verification**: Confirm `DocumentScanLoader` activates with its scanning beam and completes each stage in sequence.
   - Confirm automatic transition to `/cases/CS-8821` upon completion.

### Step 3: Flagship Scrutiny Workbench (`/cases/CS-8821`)
1. Sign out and sign in as "Scrutiny Officer". Navigate to `/cases/CS-8821`.
2. **Evidence Canvas Verification**:
   - Verify the document preview pane renders SVG overlays with accurate bounding box coordinates.
   - Click the bounding box corresponding to "Maturity Date". Verify the data extraction table on the right highlights and scrolls to the "Maturity Date" row.
   - Hover over the "Principal Amount" row in the extraction table. Verify the SVG overlay on the document preview receives an active focus ring.
3. **Audit Trail Correction**:
   - Locate the row with lower confidence ("Maturity Date", 68% confidence).
   - Click "Fix Field". Verify `ReasonModal` opens.
   - Select reason "Illegible character resolved by direct visual scrutiny", provide remarks, and click "Submit Audit Correction".
   - Confirm status updates to "CORRECTED", confidence updates to 100%, and the decision event is logged.
4. **Tenure Indicator**:
   - Verify the top summary bar displays elapsed tenure and remaining duration rather than a static date string.
5. **Rule Proofs and Cryptographic Seal**:
   - Click the "Rule Proofs" tab. Confirm Table 1.4 mathematical verification is displayed.
   - Click the "Bank Seal" tab. Confirm the Ed25519 signature verification block is displayed.

### Step 4: Master Instrument Directory (`/instruments`)
1. Navigate to `/instruments`.
2. Inspect the "Tenure & Holding Progress" column:
   - Confirm every instrument row contains a visual progress bar, elapsed tenure percentage, and remaining duration badge.
3. Test filtering:
   - Search for "State Bank" in the search field.
   - Filter by status "Expiring Soon".
   - Confirm client-side filtering executes instantly without layout shift.

### Step 5: Maturity Surveillance Calendar (`/calendar`)
1. Navigate to `/calendar`.
2. Review the advance notification cards (90 days, 60 days, 30 days, Matured).
3. Click day "31" on the monthly grid.
4. Verify the drawer displays the two instruments maturing on that date, complete with quick action links.

### Step 6: Statutory Release Desk (`/release-desk`)
1. Sign in as "Approving Authority (Checker)" and navigate to `/release-desk`.
2. Inspect the Clause 6.46 multi-bureau clearances table:
   - Confirm PGRC, Vigilance Cell, and Grant Bureaus show "CLEARED".
3. Inspect premature penalty calculations:
   - Confirm the penalty assessment displays ₹ 0 with legal justification.
4. Click "Sign & Transmit Release Instruction to Bank".
5. Confirm simulated Ed25519 dispatch completes and status updates to "RELEASED".

### Step 7: Synthetic Verification Lab (`/test-lab`)
1. Sign in as "Bureau Administrator" and navigate to `/test-lab`.
2. Click "Run All Verification Tests".
3. Verify that all 8 statutory test cases execute and report "PASSED".

---

## 6. Audit File Logging Specification

Record results into [`docs/frontend/AUDIT_RESULTS.md`](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/AUDIT_RESULTS.md) using the following structured format across all three cycles:

```markdown
# Playwright Audit & Remediation Log: FDR Setu

## Cycle 1: Baseline Structural & Taste Inspection
- **Timestamp**: [ISO 8601]
- **Routes Audited**: All 9 routes
- **Visual & Taste Score**: [Score / 10]
- **Identified Defects**:
  1. [Defect description | File path | Severity]
- **Applied Code Fixes**:
  1. [Source file modified | Specific adjustment implemented]

## Cycle 2: Interactive State & Animation Inspection
- **Timestamp**: [ISO 8601]
- **Verification of Cycle 1 Fixes**: [Confirmed / Regressed]
- **Identified Defects**:
  1. [Interaction or animation issue | File path | Severity]
- **Applied Code Fixes**:
  1. [Source file modified | Specific adjustment implemented]

## Cycle 3: Zero-Defect Polish & Production Hardening
- **Timestamp**: [ISO 8601]
- **Final Visual & Taste Score**: [Score / 10]
- **Component Compliance Matrix**: 100% compliant (TenureIndicator, DocumentScanLoader, RupeeInput, EvidenceCanvas active)
- **Console & Network Hygiene**: 0 runtime exceptions, 0 failed network calls
- **Verification Gate**:
  - `npm run lint` -> Passed (0 errors, 0 warnings)
  - `npm run build` -> Passed (0 errors)
- **Status**: Production Ready
```

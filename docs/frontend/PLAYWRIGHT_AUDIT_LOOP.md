# Autonomous Playwright UI & Functional Audit Loop: FDR Setu

This document defines the automated visual, functional, and structural inspection and remediation loop for the FDR Setu application running on `http://localhost:5173`.

---

## 1. Iterative Three-Cycle Audit & Remediation Protocol

The inspection agent must execute an iterative three-round loop: **Audit -> Fix -> Audit -> Fix -> Audit -> Fix**.

Results from each cycle are saved to [`docs/frontend/AUDIT_RESULTS.md`](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/AUDIT_RESULTS.md), code adjustments are immediately applied to the source files, and subsequent cycles verify that previous defects have been resolved.

```
Cycle 1: Baseline Structural & Taste Audit
  ├── Inspect all 9 routes on http://localhost:5173
  ├── Record baseline defects in docs/frontend/AUDIT_RESULTS.md
  └── Implement code fixes in apps/web/src/

Cycle 2: Interactive State & Animation Audit
  ├── Re-inspect dynamic interactions, loaders, and modals
  ├── Record secondary observations in docs/frontend/AUDIT_RESULTS.md
  └── Implement secondary refinements in apps/web/src/

Cycle 3: Zero-Defect Polish & Production Hardening
  ├── Full sweep across all routes and user personas
  ├── Record final scorecard and compliance matrix in docs/frontend/AUDIT_RESULTS.md
  └── Execute npm run lint and npm run build verification gates
```

---

## 2. Core Evaluation Directives

You are operating as a Lead Frontend Engineer and Principal Product Designer. Your mission is to audit the live running portal, identify and eliminate any generic enterprise defaults, verify that all bespoke primitives are active, and ensure that information is clear, clean, and self-explanatory without unnecessary walls of text.

### Key Criteria
1. **No Raw Uninformative Dates**:
   - Every instrument date must utilize `TenureIndicator`.
   - Table rows and detail cards must render: exact calendar date, elapsed tenure micro-bar (such as `2.5 / 10 Years`), remaining duration (such as `7.5 Years Remaining` or `12 Days Left`), and statutory urgency status.
2. **Document Analysis Scanner**:
   - When a deposit document or receipt is uploaded on `/submit/online`, the `DocumentScanLoader` component must execute its 5-stage pipeline animation (SHA-256 Vault Hash -> PyMuPDF Vector Text -> RapidOCR Neural Recognition -> Table 1.4 Math Proof -> SimBank Ed25519 Cryptographic Check).
3. **Authentic Multi-Role Sign-In**:
   - The user signs in via `/login` as distinct personas (Institution Representative, Scrutiny Officer, Approving Authority Checker, Bureau Administrator).
   - Sign out from the top bar returns the user to `/login` to sign in under another role.
4. **Zero Visual Clutter**:
   - No generic tutorial cards or bloated chatbot copy.
   - Clean structural dividers (`1px solid #EAEAEA`), warm off-white canvas (`#FBFBFA`), and muted pastel status pills.

---

## 3. Playwright Viewport & Configuration

- **Target URL**: `http://localhost:5173`
- **Viewport**: Desktop only (`width: 1440, height: 900`). Do not test mobile viewports.
- **Console Listener**: Listen for any runtime errors or unhandled rejections. Report any failure immediately.

---

## 4. Systematic Inspection Script

### Step 1: Authentication & Role Selection (`/login`)
1. Open `http://localhost:5173/login`.
2. Inspect the login card and verify clear separation between "AICTE Officer" and "Institution User".
3. Test signing in as "2. Scrutiny Officer". Confirm navigation to `/`.
4. Inspect the top navigation bar: confirm the active user is displayed as "Officer R. Sharma | SCRUTINY_OFFICER" with the persistent SimBank status badge.
5. Click "Sign Out". Confirm navigation returns to `/login`.
6. Sign in as "1. Institution User". Confirm navigation to `/` renders the institution-specific deposit summary.

### Step 2: Online Deposit Submission & Document Scanner (`/submit/online`)
1. While logged in as "Institution User", navigate to `/submit/online`.
2. Test Table 1.4 live calculations:
   - Select "Engineering and Technology (UG)" with "Owned Land". Confirm required sum equals ₹ 35,00,000.
   - Switch land status to "Leased Land or Building (2.0x Statutory Multiplier)". Confirm required sum updates dynamically to ₹ 70,00,000.
3. Test `RupeeInput`:
   - Enter `7000000`. Confirm commas are formatted (`₹ 70,00,000`) and the subtitle reads "Rupees Seventy Lakh Only".
4. Upload documents:
   - Click both "Payment Bank Receipt" and "Affidavit-3". Confirm both show green verified badges.
5. Click "Register Deposit Record":
   - **Essential Check**: Verify that `DocumentScanLoader` appears with its scanning beam and executes all 5 automated stages sequentially:
     1. Document Ingestion & Hash Registration
     2. Vector PDF Text Layer Extraction
     3. RapidOCR Neural Character Recognition
     4. Statutory Table 1.4 Clause Math Proof
     5. SimBank Cryptographic Seal Verification
   - Confirm that upon completion, the browser navigates directly to `/cases/CS-8821`.

### Step 3: Flagship Scrutiny Workbench (`/cases/CS-8821`)
1. Sign out and sign in as "Scrutiny Officer". Navigate to `/cases/CS-8821`.
2. **Evidence Canvas Verification**:
   - Confirm the left pane renders the State Bank of India certificate with point-accurate SVG bounding boxes.
   - Click the bounding box for "Maturity Date". Confirm the right-hand table highlights and scrolls to the "Maturity Date" row.
   - Hover over the "Principal Amount" row in the table. Confirm the canvas bounding box receives an active outline.
3. **Inline Field Correction with Audit Modal**:
   - On the low-confidence "Maturity Date" row (68% confidence), click "Fix Field".
   - Confirm `ReasonModal` opens. Select reason "Illegible character resolved by direct visual scrutiny", enter notes, and confirm.
   - Verify the field status changes to "CORRECTED", confidence updates to 100%, and the decision notification confirms the audit event was recorded.
4. **Header Tenure Indicator**:
   - Confirm the top header renders the `TenureIndicator` micro-bar showing elapsed holding progress rather than a flat raw date.
5. **Rule Proofs & Bank Seal**:
   - Switch to "Rule Proofs" tab. Verify Table 1.4 arithmetic proof is displayed.
   - Switch to "Bank Seal" tab. Confirm the Ed25519 cryptographic certificate from SimBank is verified.

### Step 4: Master Instrument Directory (`/instruments`)
1. Navigate to `/instruments`.
2. Verify the "Tenure & Holding Progress" column:
   - Confirm every instrument renders the visual tenure progress bar, elapsed percentage, and days remaining badge.
3. Test search box with "State Bank" and status filter with "Expiring Soon". Confirm instant client-side filtering without layout shifting.

### Step 5: Maturity Surveillance Calendar (`/calendar`)
1. Navigate to `/calendar`.
2. Inspect the 90-day, 60-day, 30-day, and Matured alert tiles.
3. Click day "31" on the calendar grid. Confirm the lower inspection card loads the two instruments maturing on that date with quick action buttons.

### Step 6: Statutory Release Desk (`/release-desk`)
1. Sign in as "3. Approver (Checker)" and navigate to `/release-desk`.
2. Verify the multi-bureau clearance table shows PGRC, Vigilance Cell, and Grant Bureaus all marked "CLEARED".
3. Verify the premature penalty calculation shows ₹ 0 deduction with statutory clause justification.
4. Click "Sign & Transmit Release Instruction to Bank".
5. Confirm the simulated Ed25519 dispatch completes and the status badge updates to "RELEASED".

### Step 7: Synthetic Verification Lab (`/test-lab`)
1. Sign in as "4. Bureau Admin" and navigate to `/test-lab`.
2. Click "Run All Verification Tests".
3. Confirm all 8 statutory test cases execute and report "PASSED" with a 100% pass rate.

---

## 5. Audit Results Log Format

The agent outputs findings to [`docs/frontend/AUDIT_RESULTS.md`](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/AUDIT_RESULTS.md) with sections for Cycle 1, Cycle 2, and Cycle 3:

- **Visual Cleanliness**: Absence of dark heavy shadows, garish colors, or overcrowded rows.
- **Component Consistency**: Utilization of `TenureIndicator`, `DateSelector`, `RupeeInput`, `SearchableSelect`, and `DocumentScanLoader` across all views.
- **Console Hygiene**: 0 JavaScript runtime errors, 0 failed network requests, and 0 missing assets.
- **Code Remediation Verification**: Explicit documentation of code edits performed in each cycle.

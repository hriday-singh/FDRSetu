# Case Scrutiny Workbench (`/cases/:id`)

This document defines the flagship scrutiny interface where AICTE officers examine submitted documents, verify OCR extractions against typed claims, evaluate automated handbook checks, check bank seals, and record regulatory decisions.

## 1. Dual-Pane Desktop Architecture

On desktop screens (`>= 1280px`), the workbench displays an asymmetric two-pane layout:
- **Left Pane (50% width)**: `EvidenceCanvas` rendering the high-resolution PDF canvas with interactive bounding box overlays.
- **Right Pane (50% width)**: Tabbed scrutiny console containing extracted data, handbook checks, letter protection clauses, bank verification, and the maker-checker decision drawer.

On mobile screens (`< 1280px`), the panes stack into toggled tabs: `[ Document Evidence ]` and `[ Scrutiny Data ]`.

### Layout Wireframe (`/cases/:id`)

```
+----------------------------------------------------------------------------------------------------+
| Case CS-8821: Apex Tech Institute | Instrument: SBI-FD-2024-9182 | Priority: [HIGH] | [Audit Trail]|
+-------------------------------------------------------------------+--------------------------------+
| LEFT PANE: EVIDENCE VIEWER                                        | RIGHT PANE: SCRUTINY TABS      |
|                                                                   | [Fields] [Checks] [Letter]     |
| [ Page 1 of 2 ] [ - Zoom + ] [ Fit Width ] [ Rotate ]             | [Bank Seal] [Audit Log]        |
|                                                                   |                                |
| +---------------------------------------------------------------+ | EXTRACTED FIELD VERIFICATION   |
| |  [PDF CANVAS]                                                 | | Field        | Typed   | OCR   |
| |                                                               | |--------------+---------+-------|
| |  STATE BANK OF INDIA                       DATE: 14/04/2024   | | Principal    | 35 Lakh | 35 L  |
| |  +----------------------------------------------------------+ | | [Match] 98% confidence         |
| |  | FIXED DEPOSIT RECEIPT                                    | | |                                |
| |  | Account No: 38291048291  [ Box: FDR No. - 96% ]         | | | FDR Number  | 3829104 | 382910|
| |  | Beneficiary: AICTE & Trust [ Box: Holders - 94% ]        | | | [Match] 96% confidence         |
| |  | Amount: Rs. 35,00,000/-  [ Box: Amount - 98% ]          | | |                                |
| |  | Maturity Date: 14/04/2034 [ Box: Low Conf - 68% (Amber) ]| | | Maturity    | 14/04/34| 14/04?|
| |  +----------------------------------------------------------+ | | [!] Low Conf 68%  [ Fix Field ]|
| |                                                               | |                                |
| |                                                               | | Joint Holders | AICTE   | AICTE |
| |                                                               | | [Match] 94% confidence         |
| +---------------------------------------------------------------+ +--------------------------------+
| Selected Box: Maturity Date (Points: x=140, y=320, w=110, h=24)   | DECISION CONSOLE               |
| Extracted Raw Text: "14/04/2034"                                  | Scrutiny State: Pending Fix    |
| Pipeline Method: RapidOCR (PP-OCRv5 on ONNX Runtime)              | [ Return Case ] [ Accept Case ]|
+-------------------------------------------------------------------+--------------------------------+
```

---

## 2. Left Pane: `EvidenceCanvas` Specifications

The document viewer uses `pdfjs-dist` to render vector pages directly onto an HTML5 canvas element with an SVG coordinate layer above it.

### Core Interactions
1. **Interactive Bounding Box Layer**:
   - Each extracted field is highlighted by a lightweight SVG rectangle whose dimensions match the points defined in `field_extract.box`.
   - Normal bounding boxes: crisp charcoal outline (`#111111`) with transparent fill.
   - Low confidence (< 85%) or discrepancy boxes: warning amber outline (`#8C5E00`) with soft amber tint (`rgba(251, 243, 219, 0.45)`).
2. **Two-Way Cross Highlighting**:
   - Clicking a bounding box on the PDF canvas scrolls the right-hand scrutiny table directly to that field and highlights its row.
   - Hovering over a row in the right-hand scrutiny table draws an active focus ring around the corresponding bounding box on the PDF canvas.
3. **Multi-Page Navigator**:
   - Horizontal thumbnail strip at the bottom of the left pane for switching between deposit receipts, bank letters, and affidavits.

---

## 3. Right Pane: Tabbed Scrutiny Console

### Tab 1: Extracted Field Verification (`[Fields]`)
Displays a comparison table between typed institution claims and pipeline OCR extractions.

| Field Name | Typed Value | Extracted Value | Confidence | Verification Status | Action |
|---|---|---|:---:|:---:|---|
| Principal Amount | ₹ 35,00,000 | ₹ 35,00,000 | 98.4% | Matched | None |
| Instrument Number | SBI-FD-2024-9182 | SBI-FD-2024-9182 | 96.1% | Matched | None |
| Issue Date | 14 Apr 2024 | 14/04/2024 | 94.2% | Matched | None |
| Maturity Date | 14 Apr 2034 | 14/04/2034 | 68.0% | Low Confidence | `[ Fix Field ]` |
| Beneficiary Lien | Member Secretary AICTE | Member Secretary AICTE | 92.5% | Matched | None |
| Bank Name | State Bank of India | State Bank of India | 99.0% | Matched | None |

#### Inline Field Correction Flow
When an officer clicks `[ Fix Field ]`:
1. Opens `ReasonModal`.
2. Displays the original OCR string, the typed institution string, and an input for the corrected value.
3. Requires an explicit reason selection (such as `Illegible numeral resolved by human scrutiny`).
4. Upon confirmation, the table updates immediately to display both the original extraction and the corrected value, tagged with the officer name and timestamp.

---

### Tab 2: Handbook Rule Checks (`[Checks]`)
Evaluates the eight automated pipeline stages, citing handbook clauses and displaying mathematical proofs.

#### Check Cards
1. **Amount Verification (Table 1.4)**:
   - Clause Citation: `APH 2024-27 Clause 1.12, Table 1.4, Page 10`.
   - Arithmetic: `Base (Engineering UG) = ₹ 35,00,000 * Land Multiplier (1.0x) = ₹ 35,00,000`.
   - Outcome: `PASSED` (Deposit equals required sum).
2. **Tenure Verification**:
   - Clause Citation: `APH 2024-27 Clause 1.12(i)`.
   - Arithmetic: `14 Apr 2034 - 14 Apr 2024 = 10 Years (3652 Days)`.
   - Outcome: `PASSED` (Complies with 10-year holding requirement).
3. **Duplicate Instrument Check**:
   - Outcome: `PASSED` (SHA-256 unique across vault; no collision on structured key `BANK_SBI_38291048291`).
4. **Digital Signature Check**:
   - Clause Citation: `APH Clauses 1.4.3 and 1.4.6`.
   - Outcome: `PASSED` (Affidavit-3 contains valid cryptographic signature).

---

### Tab 3: Letter Protection Clauses (`[Letter]`)
Scans bank confirmation letters and Certificate-3 for mandatory legal protections.

- **Mandatory Protections Inspected**:
  - `Lien in Favor of AICTE`: Found on page 1, paragraph 2 ("...marked lien in favor of Member Secretary, AICTE...").
  - `No Prior Mortgage or Loan`: Found on page 1, paragraph 3 ("...free from any prior encumbrance, loan, or overdraft facility...").
  - `No Premature Encashment Without NOC`: Found on page 1, paragraph 4 ("...shall not be released or encashed without prior written NOC from AICTE...").
- Matches are rendered with direct quotes from the document text. Missing protective clauses trigger an amber warning.

---

### Tab 4: Bank Confirmation & Seal Check (`[Bank Seal]`)

Displays whether the deposit is confirmed by the issuing bank.

#### Scenario A: Simulated Bank (SimBank via QR / Ed25519)
- Visual Banner: Pale blue card reading `SIMULATED BANK RECORD (SimBank Port 8001)`.
- Certificate ID: `SIM-CERT-2024-9912048`.
- Public Key ID: `simbank-ed25519-key-01` (Verified against trusted key directory).
- Seal Verification Status: `CRYPTOGRAPHICALLY VALID`.
- Discrepancies between Seal and OCR: `None (0 fields differ)`.

#### Scenario B: Physical Manual Bank Dispatch
- Shows dispatch reference number for physical letter sent to the Branch Manager.
- Log reply status: `Awaiting Manual Letter / Email Confirmation`.

---

### Tab 5: Audit Log & Chain Verification (`[Audit Log]`)

Renders the immutable hash-chained event stream for this case:
- `14 Apr 2024, 11:20 AM`: Case ingested from online submission (SHA-256: `8a7c...`).
- `14 Apr 2024, 11:21 AM`: RapidOCR extracted 6 fields (Average confidence: 91.2%).
- `14 Apr 2024, 11:21 AM`: SimBank QR decoded and Ed25519 certificate verified.
- `14 Apr 2024, 02:45 PM`: Officer R. Sharma corrected Maturity Date (Reason: verified against receipt image).

---

## 4. Decision Console & Maker-Checker Control

Located at the bottom of the right pane.

### Control Rules
- **Disabled State with Explanatory Cue**:
  - If a low-confidence critical field remains uncorrected, the `[ Accept Deposit ]` button is disabled with a visible tooltip: `Correct all low-confidence fields before accepting`.
  - If the officer is also the maker who uploaded or edited the case, the final approval requires a second checker.
- **Available Actions**:
  - `[ Return for Clarification ]`: Opens `ReasonModal` to specify documents needed from the institution.
  - `[ Reject Submission ]`: Requires senior scrutiny reason and cites handbook violations.
  - `[ Accept & Forward to Checker ]`: Records the maker recommendation and advances the case to the approval queue.

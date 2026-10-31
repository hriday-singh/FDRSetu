# Role Dashboards, Triage Queues, and Instrument Directory

This document specifies the primary operational dashboards, triage worklists, and the master instrument registry.

## 1. Role-Adaptive Home Dashboard (`/`)

The home view automatically adapts its layout depending on whether an institution representative, a scrutiny officer, or a bureau administrator is logged in.

### A. Scrutiny Officer Workbench (`Role: Scrutiny / Approving Officer`)

Officers focus on throughput, accuracy, and discrepancy resolution. The screen opens directly with action queues and key metric cards.

#### Layout Wireframe

```
+----------------------------------------------------------------------------------------------------+
| Scrutiny Workbench                                                      [ Refresh ] [ Export Summary]|
+----------------------------------------------------------------------------------------------------+
| METRIC TILES                                                                                       |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
| | Needs Correction   | | Needs Scrutiny     | | Awaiting Bank      | | Release Clearances |       |
| | 12                 | | 28                 | | 07                 | | 05                 |       |
| | 4 Critical         | | 9 High Priority    | | 2 SimBank, 5 Manual| | 2 Final Approval   |       |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
+----------------------------------------------------------------------------------------------------+
| PRIORITY WORKLIST (Top 10 Urgent Cases)                                  [ View Full Queue -> ]    |
| [Search Case ID, Institute...] [Filter: Priority v] [Filter: Route v]                              |
+----------------------------------------------------------------------------------------------------+
| Case ID | Institution Name    | Type    | Amount (INR) | Issue Date | Priority | Status   | Action |
|---------+---------------------+---------+--------------+------------+----------+----------+--------|
| CS-8821 | Apex Tech Institute | Online  |  15,00,000   | 14-04-2026 | Critical | Low Conf | Review |
| CS-8819 | Modern Poly College | Legacy  |  35,00,000   | 10-02-2024 | High     | Mismatch | Review |
| CS-8814 | Saraswati Institute | Renewal |  15,00,000   | 28-09-2026 | High     | Unsigned | Review |
| CS-8809 | National Engg Trust | Online  |  70,00,000   | 01-10-2026 | Medium   | Extracted| Review |
+----------------------------------------------------------------------------------------------------+
| RECENT AUDIT ACTIVITY (Last 5 System Events)                                                       |
| - 10:42 AM: Officer R. Sharma corrected principal amount on Case CS-8812 (Reason: Typo in OCR)     |
| - 10:15 AM: SimBank Ed25519 sealed certificate confirmed for Case CS-8804                          |
| - 09:30 AM: Second approver K. Varma signed Release Sanction for Case RL-1092                      |
+----------------------------------------------------------------------------------------------------+
```

#### Metric Tile Specification
- Each metric card displays:
  - Total count in large tabular numerals (`font-family: var(--font-mono)`).
  - Secondary breakdown in muted pastel badge (for example: `4 Critical`).
  - Direct click on any tile navigates immediately to the corresponding triage queue.

---

### B. Institution Portal Dashboard (`Role: Institution User`)

Institutions need a clear, reassuring overview of their deposit balances, active guarantees, and submission statuses.

#### Layout Wireframe

```
+----------------------------------------------------------------------------------------------------+
| Institution: St. Xavier Institute of Technology (Permanent ID: 1-9482103)                          |
+----------------------------------------------------------------------------------------------------+
| DEPOSIT STATUS SUMMARY                                                                             |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
| | Active Deposits    | | Total Value Held   | | Maturing in 90 Days| | Release Requests   |       |
| | 3 Instruments      | | ₹ 65,00,000        | | 1 Instrument       | | 1 Under Review     |       |
| | All Active         | | Verified           | | Needs Action       | | Case RL-104        |       |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
+----------------------------------------------------------------------------------------------------+
| ACTIVE STATUTORY INSTRUMENTS                                                                       |
| [ + Submit New Online Deposit ]  [ + Submit Legacy FDR ]  [ + Request Deposit Release ]            |
+----------------------------------------------------------------------------------------------------+
| FDR / Trans No.  | Bank Name       | Principal    | Maturity Date | Tenor Remaining | Status       |
|------------------+-----------------+--------------+---------------+-----------------+--------------|
| SBI-FD-2024-9182 | State Bank Ind  | ₹ 35,00,000  | 14-04-2034    | 7 yrs, 5 mos    | [Active]     |
| PNB-FD-2018-4421 | Punjab Nat Bank | ₹ 15,00,000  | 12-11-2026    | 12 days         | [Expiring]   |
| AXIS-ONL-2026-09 | Axis Bank       | ₹ 15,00,000  | 05-08-2036    | 9 yrs, 9 mos    | [Active]     |
+----------------------------------------------------------------------------------------------------+
| SUBMISSION TRACKER                                                                                 |
| Shows progress bar: Uploaded -> OCR Extraction -> Scrutiny Review -> Bank Confirmation -> Active   |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. Dedicated Triage Queues (`/queues/:queue`)

Triage queues divide incoming cases by actionable category so officers can work without context switching.

### Supported Queue Routes
1. `/queues/needs-correction`: Low OCR confidence (< 85%) on critical fields (Principal Amount, FDR Number, Maturity Date, Beneficiary Name) requiring human verification.
2. `/queues/needs-review`: Cases with complete extraction but triggered handbook rule checks (such as Table 1.4 amount deficits, leased land multipliers, or private trust lien notes).
3. `/queues/awaiting-bank`: Cases awaiting SimBank certificate receipt or manual bank confirmation letters.
4. `/queues/awaiting-clearance`: Matured or voluntary release requests awaiting multi-bureau sign-offs (PGRC, Vigilance Cell, Grants).

### Queue Table Interface

The table uses `TanStack Table` with responsive column definitions:
- **Case Reference**: Monospace link to `/cases/:id`.
- **Institution Name and Permanent ID**: Primary line with institution title; secondary line with state and district.
- **Instrument Details**: Type (Online, FDR, RPGF), Principal amount with Indian formatting (`₹ 15,00,000`).
- **Primary Flag / Reason**: A concise pill tag showing the exact triggering rule (for example: `Table 1.4 Shortfall`, `Affidavit Date Mismatch`, `OCR Unclear`).
- **Age in Queue**: Elapsed days since case creation.
- **Action Column**: Single button labeled `Open Scrutiny`.

---

## 3. Master Instrument Directory (`/instruments`)

The definitive central registry of every statutory instrument ever recorded in the portal.

### Search and Filter Bar
- **Global Search Box**: Searches FDR number, transaction reference, institution name, or trust name.
- **Bank Filter**: Dropdown with multi-select capability across authorized commercial banks.
- **Status Filter**: Multi-select pills (`Active`, `Expiring`, `Matured`, `Renewed`, `Released`, `Closed`).
- **Amount Range**: Min and Max input fields using `RupeeInput`.
- **Maturity Date Range**: Custom `DateSelector` range popover with quick filters:
  - `Maturing in 30 Days`
  - `Maturing in 90 Days`
  - `Matured (Pending Action)`
  - `Next Financial Year`

### Data Grid Columns
1. **Instrument ID**: Monospace identifier.
2. **Institution**: Institute name and Permanent ID.
3. **Route**: Badge (`Online`, `Legacy FDR`, `RPGF`).
4. **Issuing Bank & Branch**: Name and IFSC code.
5. **Principal Amount**: Formatted in Indian rupees with tabular figures.
6. **Issue Date & Maturity Date**: Formatted as `DD MMM YYYY`.
7. **Lien AICTE**: Badge showing `Confirmed` or `Unconfirmed`.
8. **Lifecycle Status**: Visual pill badge.
9. **Row Actions**: Action menu providing `View Case History`, `Download Evidence Packet`, and `Audit Trail`.

### Pagination and Density
- Server-side pagination fixed at 50 rows per page.
- Table density toggle: `Compact` (36px row height) or `Standard` (48px row height) for comfortable viewing on high-resolution displays.

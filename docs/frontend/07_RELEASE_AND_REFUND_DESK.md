# Release and Refund Desk Views

This document defines the statutory release and refund workflow views: the institution release submission (`/release/new`) and the bureau release desk (`/release-desk`).

## 1. Statutory Context (APH Clause 6.46 and Clause 7.7)

Security deposit releases must follow the strict four-document rule under APH Clause 6.46:
1. Formal Institution Request Letter.
2. Affidavit-6 (declaring the instrument was not mortgaged or previously released).
3. Copy of the original FDR, RPGF demand draft, or online payment receipt.
4. Latest Letter of Approval (LoA) or Extension of Approval (EoA).

Clearances are required from three internal AICTE bureaus: Public Grievance Redressal Cell (PGRC), the Vigilance Cell, and Grant Bureaus. For physical FDRs, AICTE issues an NOC. For online RTGS deposits, AICTE issues a Sanction Order.

---

## 2. Institution Release Request View (`/release/new`)

### Layout Wireframe (`/release/new`)

```
+----------------------------------------------------------------------------------------------------+
| Request Security Deposit Release                                                                   |
+----------------------------------------------------------------------------------------------------+
| 1. SELECT STATUTORY DEPOSIT                                                                        |
| Deposit Instrument Reference                                                                       |
| [ SBI-FD-2016-8812 | ₹ 35,00,000 | Matured on 14 Apr 2026 | State Bank of India              v] |
|                                                                                                    |
| Release Category: (o) Maturity Completed (10 Years)     ( ) Voluntary Pre-Closure / Programme Cut  |
+----------------------------------------------------------------------------------------------------+
| 2. FOUR MANDATORY EVIDENCE DOCUMENTS (Clause 6.46)                                                 |
| +-----------------------------------------------+ +-----------------------------------------------+ |
| | 1. Official Request Letter                    | | 2. Affidavit-6 (Executed on Stamp Paper)      | |
| | Selected: release_request_letter.pdf (320 KB) | | Selected: affidavit_6_executed.pdf (510 KB)   | |
| | SHA-256: 3c91a0... [ Preview ]                | | DSC Valid: Yes [ Preview ]                    | |
| +-----------------------------------------------+ +-----------------------------------------------+ |
| +-----------------------------------------------+ +-----------------------------------------------+ |
| | 3. Original Deposit Receipt Copy              | | 4. Latest LoA or EoA Letter                   | |
| | Selected: sbi_fdr_copy_verified.pdf (780 KB)  | | Selected: aicte_eoa_2026_27.pdf (410 KB)      | |
| | SHA-256: 7f81b2... [ Preview ]                | | SHA-256: 1d92c3... [ Preview ]                | |
| +-----------------------------------------------+ +-----------------------------------------------+ |
+----------------------------------------------------------------------------------------------------+
| 3. STATUTORY DECLARATIONS                                                                          |
| [ ] Embezzlement Declaration: Does the institution, trust, or trustees have any pending matter,    |
|     inquiry, or proceeding with government bodies, law enforcement, or commercial banks?           |
|     (o) No, zero pending proceedings            ( ) Yes, pending inquiry exists                    |
|                                                                                                    |
| [X] I declare under oath that the deposit has not been mortgaged, pledged, or encumbered.          |
| [X] I confirm that all student fees, scholarships, and staff gratuities are cleared.               |
|                                                                                                    |
| [ Cancel ]                                                       [ Submit Release Request -> ]     |
+----------------------------------------------------------------------------------------------------+
```

---

## 3. Bureau Officer Release Desk (`/release-desk`)

Officers track release applications, compute statutory penalties (if pre-mature under Clause 7.7), gather clearance sign-offs from internal bureaus, and execute Ed25519-signed instructions to SimBank.

### Layout Wireframe (`/release-desk`)

```
+----------------------------------------------------------------------------------------------------+
| Release Desk: Case RL-1092 | Institution: Apex Institute of Technology                             |
| Target Instrument: SBI-FD-2016-8812 | Principal: ₹ 35,00,000 | Maturity Date: 14 Apr 2026 (Matured)|
+----------------------------------------------------------------------------------------------------+
| 1. STATUTORY PRE-CHECKS & PENALTY ARITHMETIC                                                       |
| Maturity Status: MATURED (10 Years Completed) -> Certificate-3 waiver applied per Clause 6.46       |
| Document Packet: 4 of 4 Mandatory Documents Uploaded and Verified                                  |
| Affidavit-6 Verification: PASSED (Digitally Signed, No Lien Declared)                              |
| Premature Penalty (Clause 7.7): ₹ 0 (Completed full tenure)                                        |
| Net Release Amount Payable: ₹ 35,00,000                                                            |
+----------------------------------------------------------------------------------------------------+
| 2. MULTI-BUREAU CLEARANCES                                                                         |
| Unit                  | Status     | Cleared By      | Clearance Date | Remarks / Reference        |
|-----------------------+------------+-----------------+----------------+----------------------------|
| Public Grievance (PGRC| [CLEARED]  | Officer N. Rao  | 20 Oct 2026    | Zero pending complaints    |
| Vigilance Cell        | [CLEARED]  | Officer S. Iyer | 22 Oct 2026    | No disciplinary matters    |
| Grant Bureaus         | [CLEARED]  | Officer D. Sen  | 24 Oct 2026    | All grant accounts settled |
| External Law Agency   | [NOT REQ]  | System Rule     | Automated      | Embezzlement flag is FALSE |
+----------------------------------------------------------------------------------------------------+
| 3. NOC OR SANCTION GENERATION                                                                      |
| Document Type: APPROVAL BUREAU NOC (Fixed Deposit Receipt Route)                                   |
| Reference Number: AICTE/REG/NOC/2026/8812 | Date of Issue: 31 Oct 2026                            |
| Generated PDF: [ aicte_noc_sbi_8812.pdf ] [ Download Preview ]                                    |
+----------------------------------------------------------------------------------------------------+
| 4. DUAL APPROVER SIGN-OFF & SIMBANK INSTRUCTION DISPATCH                                           |
| Scrutiny Preparer: Officer R. Sharma | Prepared on: 28 Oct 2026, 14:15                              |
| Final Approver:     Officer K. Varma  | Role: Approving Authority (Different from Preparer)        |
|                                                                                                    |
| SimBank Dispatch Protocol:                                                                         |
| Signed Instruction: Ed25519 Canonical JSON payload with key 'aicte-release-signer-01'              |
| SimBank Target: http://localhost:8001/api/v1/instructions/release                                  |
| SimBank Current Status: READY TO RECEIVE INSTRUCTION                                               |
|                                                                                                    |
| [ Reject Request ]                                [ Sign & Transmit Release Instruction to Bank ]  |
+----------------------------------------------------------------------------------------------------+
```

### Maker-Checker Enforcement
- The button `[ Sign & Transmit Release Instruction to Bank ]` is strictly disabled if the logged-in officer is identical to the scrutiny preparer (`Officer R. Sharma`). A tooltip states: `Dual-approver rule enforced: Final release requires an independent approving officer`.
- When the authorized approving officer signs, the frontend submits the request to `/release/cases/:id/dispatch`. The API signs the instruction using its Ed25519 key and sends it to SimBank.
- SimBank returns an Ed25519-signed receipt acknowledgement. The UI immediately updates the lifecycle status to `RELEASED` and closes the case.

# Institution Submission Flows

This document specifies the submission views through which educational institutions submit statutory security deposit evidence to the AICTE portal.

## 1. Overview of Submission Routes

Institutions register three types of deposit records:
1. **Online Payment Deposit (`/submit/online`)**: Standard for modern approvals (from academic year 2018-19 onwards). Involves RTGS/NEFT payment receipts, transaction reference numbers, and Affidavit-3.
2. **Legacy FDR or RPGF Record (`/submit/legacy`)**: Physical deposit receipts issued by commercial banks before digital payment transition. Involves scanned instruments, bank endorsement letters, and lien certificates.
3. **Renewal or Replacement (`/submit/renewal/:id`)**: Extension or replacement of an existing statutory instrument, maintaining lineage with the original deposit record.

---

## 2. Online Deposit Submission View (`/submit/online`)

### Layout Wireframe

```
+----------------------------------------------------------------------------------------------------+
| Submit Statutory Security Deposit (Online Payment Route)                                           |
+----------------------------------------------------------------------------------------------------+
| 1. INSTITUTION & APPLICATION CONTEXT                                                               |
| Permanent Institute ID       Academic Year         Application Number                              |
| [ 1-9482103                ] [ 2026-2027         v] [ AICTE-APP-2026-882193                        ] |
|                                                                                                    |
| Trust or Society Name                                                                              |
| [ Saraswati Educational & Research Trust                                                         ] |
|                                                                                                    |
| Programme & Level Selection                     Land Ownership Status                              |
| [ Engineering & Technology - UG               v] [ Leased Building or Land (Multiplier: 2.0x)   v] |
|                                                                                                    |
| Regional Concession Category                                                                       |
| [ None (Standard Table 1.4 Applies)                                                              v] |
|                                                                                                    |
| Statutory Requirement Preview: Table 1.4 Base: ₹ 35,00,000 | Multiplier: 2.0x | Required: ₹ 70,00,000  |
+----------------------------------------------------------------------------------------------------+
| 2. PAYMENT & TRANSACTION DETAILS                                                                   |
| Payment Mode               Transaction / UTR Reference    Date of Remittance                       |
| [ RTGS                   v] [ SBINR52026103100091823     ] [ 31 Oct 2026              ] [Presets v]|
|                                                                                                    |
| Remitting Bank Name        Remitting Account Holder Name  Remitted Amount                          |
| [ State Bank of India    v] [ Saraswati Educational Trust] [ ₹ 70,00,000                         ] |
|                                                           (Rupees Seventy Lakh Only)               |
+----------------------------------------------------------------------------------------------------+
| 3. EVIDENCE DOCUMENT UPLOADS                                                                       |
| +-----------------------------------------------+ +-----------------------------------------------+ |
| | Online Payment Receipt (PDF / PNG / JPG)      | | Affidavit-3 Document (Digitally Signed PDF)   | |
| | [ Drag and drop or Browse file ]              | | [ Drag and drop or Browse file ]              | |
| | Selected: sbi_rtgs_receipt_70lakh.pdf (1.2 MB)| | Selected: affidavit_3_signed.pdf (840 KB)     | |
| | SHA-256: 8a7c92b... Computed                  | | Digital Signature Detected: YES (Valid DSC)   | |
| +-----------------------------------------------+ +-----------------------------------------------+ |
+----------------------------------------------------------------------------------------------------+
| 4. DECLARATIONS & SUBMISSION                                                                       |
| [X] I declare that the deposit amount is remitted in favor of Member Secretary, AICTE.             |
| [X] I confirm that this deposit is free of any third-party lien, charge, or encumbrance.           |
|                                                                                                    |
| [ Save Draft ]                                                       [ Submit Deposit Record -> ]  |
+----------------------------------------------------------------------------------------------------+
```

### Self-Explanatory Form Mechanics
- **Real-Time Requirement Calculation**: Selecting the programme (`Engineering & Technology - UG`) and land status (`Leased`) automatically displays the exact statutory required deposit amount (`₹ 70 Lakh`) directly below the selector. No separate manual handbook cross-referencing is necessary.
- **Direct Indian Rupee Input**: Entering `7000000` automatically formats to `₹ 70,00,000` with the words subtitle `Rupees Seventy Lakh Only`.
- **Instant Client-Side Document Validation**:
  - Computes the file SHA-256 hash immediately upon file selection.
  - Automatically inspects the PDF structure for cryptographic digital signatures (DSC) in compliance with AICTE clauses 1.4.3 and 1.4.6.

---

## 3. Legacy FDR Submission View (`/submit/legacy`)

For physical Fixed Deposit Receipts or RPGF (Regional Post-Graduate Fund) instruments requiring manual bank confirmation.

### Key Form Fields
1. **Bank Identification**:
   - Authorized Commercial Bank (Searchable dropdown matching Schedule II banks).
   - Branch Name, City, and State.
   - Branch IFSC Code (with automated lookup validation).
2. **Instrument Coordinates**:
   - Fixed Deposit Receipt Number (alphanumeric string).
   - Account Holder Names (Joint name verification: `Trust Name` and `Member Secretary, AICTE`).
   - Principal Amount (using `RupeeInput`).
   - Interest Rate percentage (`% p.a.` in monospace).
   - Deposit Issue Date (using `DateSelector`).
   - Deposit Maturity Date (using `DateSelector` with `+10 Years` preset button).
   - Calculated Maturity Value.
3. **Lien Endorsement**:
   - Lien Beneficiary: Fixed as `Member Secretary, AICTE`.
   - Lien Mark Confirmation Checkbox: `Lien noted in bank records`.
4. **Required Uploads**:
   - Scanned Copy of Original FDR (both front side and back side endorsement).
   - Bank Confirmation Letter / Certificate-3 issued by the Branch Manager.

---

## 4. Renewal or Replacement View (`/submit/renewal/:id`)

When an existing security deposit matures or must be replaced, the institution opens the renewal flow from the original instrument page.

### Layout Wireframe

```
+----------------------------------------------------------------------------------------------------+
| Renew or Replace Statutory Deposit                                                                 |
+----------------------------------------------------------------------------------------------------+
| ORIGINAL INSTRUMENT SUMMARY (Locked)                                                               |
| Original FDR No: SBI-FD-2016-8812 | Bank: State Bank of India | Principal: ₹ 15,00,000             |
| Issue Date: 12 Nov 2016           | Maturity Date: 12 Nov 2026 | Status: Matured                    |
+----------------------------------------------------------------------------------------------------+
| RENEWAL TYPE                                                                                       |
| (o) Direct Renewal of Same FDR       ( ) Replacement with New FDR      ( ) Convert to Online RTGS  |
+----------------------------------------------------------------------------------------------------+
| NEW INSTRUMENT DETAILS                                                                             |
| New FDR Number             New Issue Date           New Maturity Date       New Principal Amount   |
| [ SBI-FD-2026-9901       ] [ 12 Nov 2026          ] [ 12 Nov 2036         ] [ ₹ 15,00,000        ] |
|                                                     [ +10 Years Preset ]    (Rupees Fifteen Lakh)  |
|                                                                                                    |
| Reason for Renewal or Extension                                                                    |
| [ Extension of statutory compliance period per AICTE Approval Process Handbook Clause 1.12      ] |
+----------------------------------------------------------------------------------------------------+
| ATTACH RENEWAL EVIDENCE                                                                            |
| [ Drag and drop Renewal Advice / New Receipt ]                                                     |
| Selected: sbi_renewal_advice_2026.pdf (620 KB)                                                     |
+----------------------------------------------------------------------------------------------------+
| [ Cancel ]                                                           [ Submit Renewal Record -> ]  |
+----------------------------------------------------------------------------------------------------+
```

### Lineage Tracking
- The submission explicitly references the `parent_instrument_id`.
- The interface prevents broken chains by verifying that the new issue date connects directly with the original maturity date without an unapproved gap.

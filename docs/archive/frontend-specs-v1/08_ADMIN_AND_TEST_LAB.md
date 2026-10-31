# Rules Explorer, Admin Console, and Test Lab

This document defines the administrative and governance views of FDR Setu: the Rules Explorer (`/rules`), the Administrative Console (`/admin/*`), and the Synthetic Test Lab (`/test-lab`).

## 1. Rules Explorer (`/rules`)

The Rules Explorer makes every automated check in the portal transparent to officers and institutions. It connects algorithmic checks directly to the official AICTE Approval Process Handbook (APH) clauses.

### Layout Wireframe (`/rules`)

```
+----------------------------------------------------------------------------------------------------+
| Regulatory Rules Explorer (AICTE Approval Process Handbook)                                        |
+----------------------------------------------------------------------------------------------------+
| Active Handbook Edition: APH 2024-25 to 2026-27 (with 2026-27 Addendum)   [ Compare Editions v]     |
| [ Search Clause, Table, or Topic...                                                           ]    |
+----------------------------------------------------------------------------------------------------+
| CLAUSE DIRECTORY                                 | CLAUSE DETAIL & MATHEMATICAL LOGIC              |
| - Clause 1.12: Security Deposit & Tenure         | Clause 1.12, Table 1.4 (Page 10)                |
| - Table 1.4: Deposit Amounts by Programme        | Security Deposit Schedule for Technical Inst.   |
| - Clause 1.3.3: Inception Age Exemptions         | Status: [VERIFIED PRIMARY SOURCE]               |
| - Clause 1.4.3: Digital Signature Validity       |                                                 |
| - Clause 2.25: New Programmes in Existing Inst   | Formal Language:                                |
| - Clause 4.10: University Exemptions             | "Security Deposit shall be held for a period of |
| - Clause 6.46: Release of Security Deposit       | 10 years. Council shall retain the interest...  |
| - Clause 7.7: Premature Encashment Penalties     | The amount shall be doubled for institutions on |
|                                                  | leased land or building."                       |
|                                                  |                                                 |
|                                                  | Interactive Calculator:                         |
|                                                  | Programme: [ Engineering & Tech - UG         v] |
|                                                  | Land Type: [ Leased Land (Multiplier: 2.0x)  v] |
|                                                  | Category:  [ General Category                v] |
|                                                  | Computed Requirement: ₹ 70,00,000               |
+----------------------------------------------------------------------------------------------------+
```

### Features
- **Primary Source Citation**: Every rule states whether it is `VERIFIED` from the primary APH text, `REPORTED` from official addenda, or `PENDING` confirmation.
- **Interactive Rule Sandbox**: Officers and institutions can select programme parameters to preview the exact statutory requirement without opening a case.

---

## 2. Administrative Console (`/admin/*`)

Restricted to bureau administrators and auditors.

### Sub-Views
1. `/admin/keys`: **Trusted Bank Key Directory**:
   - Manages authorized Ed25519 public keys used to verify digital bank certificates.
   - Shows Bank Name, Key ID, Public Key (Base64), Valid From date, and Revocation Status.
   - Displays SimBank test key with label `SIMULATED BANK KEY`.
2. `/admin/banks`: **Bank Contact & Domain Registry**:
   - Master directory of scheduled commercial banks, authorized nodal officers, and official email domains (for example: `@sbi.co.in`, `@pnb.co.in`).
   - Prevents fraud by checking reply sender email domains against registered bank domains.
3. `/admin/thresholds`: **Alert & Lifecycle Settings**:
   - Configures advance alert intervals (default: 90, 60, 30, and 15 days).
   - Configures low-confidence threshold for OCR inspection (default: 85%).
4. `/admin/users`: **User & Role Management**:
   - Assigns staff members to specific regional bureaus and maker or checker permissions.

---

## 3. Synthetic Test Lab (`/test-lab`)

The Test Lab allows evaluators and auditors to run synthetic test suites against the system to verify pipeline accuracy under isolated conditions.

### Layout Wireframe (`/test-lab`)

```
+----------------------------------------------------------------------------------------------------+
| Synthetic Verification Lab                                             [ Run All Verification Tests]|
+----------------------------------------------------------------------------------------------------+
| ALL TEST DATA IS SYNTHETIC AND WATERMARKED. ZERO REAL-WORLD BANK DATA IS STORED.                   |
+----------------------------------------------------------------------------------------------------+
| AUTOMATED VERIFICATION MATRIX                                                                      |
| Test Scenario               | Expected Outcome          | Pipeline Result  | Time  | Status        |
|-----------------------------+---------------------------+------------------+-------+---------------|
| TC-01: Valid Online Deposit | Pass all Table 1.4 checks | Passed 8 of 8    | 420ms | [SUCCESS]     |
| TC-02: Leased Land Shortfall| Trigger Table 1.4 Deficit | Deficit Flagged  | 380ms | [SUCCESS]     |
| TC-03: Low-Quality OCR Scan | Trigger Low Conf Queue    | Field Conf 64%   | 890ms | [SUCCESS]     |
| TC-04: Forged SimBank Seal  | Detect Invalid Signature  | Signature Failed | 120ms | [SUCCESS]     |
| TC-05: Missing Affidavit-6  | Block Release Step        | Pre-Check Blocked| 150ms | [SUCCESS]     |
| TC-06: Premature Release    | Impose 10% Clause 7.7 Fee | Penalty ₹ 3.5L   | 190ms | [SUCCESS]     |
| TC-07: Duplicate FDR Hash   | Detect Vault Collision    | Collision Block  | 210ms | [SUCCESS]     |
| TC-08: Same Maker-Checker   | Block Final Release Order | Approval Blocked | 090ms | [SUCCESS]     |
+----------------------------------------------------------------------------------------------------+
| SUMMARY: 8 of 8 Statutory Scenarios Verified (100% Pass Rate)                                      |
+----------------------------------------------------------------------------------------------------+
```

### Verification Capabilities
- Real-time execution of synthetic documents through the intake, OCR extraction, rule engine, and SimBank signing stages.
- Proves end-to-end statutory accuracy for SIH 2026 evaluations without risking operational data contamination.

# Smart India Hackathon (SIH) Problem Statement

**Problem Statement ID:** SIH26265  
**Title:** Streamline of security deposit / FDR (Fixed Deposit Receipt) portal  
**Organization:** All India Council for Technical Education (AICTE), Ministry of Education  
**Theme:** Smart Automation  
**Category:** Software  

---

## 1. Background & Context
The All India Council for Technical Education (AICTE) regulates technical and management education institutions across India according to the Approval Process Handbook (APH). As part of the statutory requirements for granting initial approval, extension of approval, introducing new programmes or levels, or altering intake capacity, institutions must submit and maintain security deposits in the form of Fixed Deposit Receipts (FDRs) or equivalent financial instruments (RPGF) held in joint names or marked under lien to AICTE for specified lock-in periods (typically 10 years).

Traditionally, managing these security deposits involves:
- Maintaining institution-wise and instrument-wise records across hundreds of institutions.
- Manually processing and verifying physical or scanned financial instruments, FDR certificates, and bank confirmation letters.
- Monitoring validity, deposit maturity, and lock-in expiration dates across varying tenures.
- Processing complex lifecycle workflows: renewals, replacements, penalties, forfeitures, and final release/refund requests.
- Coordinating between multiple internal desks (Regional Offices, Scrutiny, Approval Bureau, Vigilance, Legal, Finance/Council) and external commercial banks.

Manual processing and fragmented records result in operational bottlenecks, delayed verification, administrative burden, risk of fraudulent or altered documents, and lack of real-time visibility into maturing deposits.

---

## 2. Objective & Expected Solution
The objective is to design, develop, and deploy a secure, unified, web-based digital workbench—**FDR Setu**—to streamline and digitize the end-to-end lifecycle of security deposits and FDRs for the AICTE Regulation Bureau and technical institutions.

The platform must provide:
1. **Central Repository:** Comprehensive, searchable repository of institution-wise and instrument-wise deposit records.
2. **Digital Document Management:** Upload, secure storage, OCR-assisted parsing, and visual side-by-side inspection of deposit certificates, bank letters, and affidavits.
3. **Verification & Discrepancy Detection:** Automated comparison between institution-submitted claims and independently verified bank confirmations; detection of amount shortfalls, maturity mismatches, missing lien endorsements, and duplicate submissions.
4. **Validity & Maturity Tracking:** Calendar views and advance tracking for instruments approaching maturity or expiration.
5. **Renewal & Replacement Monitoring:** Workflows for tracking replacements and renewals with full historical versioning and lineage.
6. **Release & Refund Workflow:** Multi-stage, maker-checker gated release desk requiring parallel clearances (Regional Office, Vigilance, Legal/PGRC, Finance) before issuing digital release sanction orders.
7. **Automated Alerts & Escalation:** Multi-level escalation (Levels 1, 2, 3) for overdue renewals, non-compliant deposits, or unauthorized bank encumbrances.
8. **Dashboard & Reporting:** Real-time visibility into active, expiring, matured, renewed, and released deposits, with downloadable audit-ready reports (PDF/CSV).
9. **Role-Based Access Control (RBAC) & Audit Trails:** Distinct role separation (Institution, Scrutiny, Approver, Clearance Units, Approval Bureau, Council, Admin, Auditor) with append-only tamper-evident audit logging.
10. **Data Security & Integrations:** Strict boundary between institution-submitted data and authorized bank communications, simulated bank protocol (SimBank) with cryptographic seals and signed release instructions, vault encryption for stored documents, and protection against unauthorized data access.

---

## 3. Mandatory Scope & Demonstration Scenarios
1. **New FDR Submission & Verification:** Institution uploads FDR certificate; automated extraction populates fields; rule engine verifies required amount against APH Table 1.4 rules; digital seal and bank lien are verified.
2. **Discrepancy & Alteration Detection:** Tampered or altered deposit receipts (e.g. modified principal amount or forged bank details) are flagged with exact field mismatches.
3. **Bank Confirmation & Lien Letter Verification:** Bank confirmation letters are analyzed for mandatory lien clauses ("held in lien to Member Secretary AICTE", "not subject to set-off or loan", "premature encashment prohibited").
4. **Approaching Maturity & Lifecycle Alerts:** Instruments approaching maturity generate automated advance reminders and renewal expectation tasks.
5. **Simulated Bank Integration (SimBank):** End-to-end cryptographic exchange: verified bank-issued seals, status checks for encumbrances/loans, and cryptographically signed release instructions.
6. **Maker-Checker Authorised Release Workflow:** Strict clearance checklist across designated desks before final approval and execution of release orders.

# FDR Setu: Final Plan

SIH 2026, problem statement SIH26265 (AICTE, Security Deposit / FDR Management Portal).
This file is the single source of truth for the build. Put it in the project root and read it first.

---

## 1. What we are building

FDR Setu is a portal for the AICTE Regulation Bureau that tracks every security deposit from submission to release. It reads and checks the evidence documents, applies the handbook rules and cites the clause for every result, and keeps "submitted by the institution" separate from "confirmed by the bank".

It has two services:

1. FDR Setu: the AICTE portal (web app and API).
2. SimBank: a separate, clearly labelled simulated bank. It issues sealed deposit certificates, answers status checks, and refuses to release a deposit unless it receives a valid signed instruction from AICTE.

The product in one line: the AICTE security-deposit workbench that shows its work.

What it is not:

- Not connected to a real bank. SimBank is a simulator that proves the protocol end to end. Real banks would have to adopt it.
- Not a fraud classifier. Flags come from rules, with plain reasons.
- Not a decision maker. People approve. The system prepares evidence and enforces the process.

---

## 2. The problem statement in plain words

The official statement asks for a secure portal with these ten capabilities. Each one has a working screen in our build.

1. Central repository of institution-wise and instrument-wise records.
2. Digital document management (upload, store, retrieve, review).
3. Verification and discrepancy detection, through authorised sources where available.
4. Automatic validity and maturity tracking with advance reminders.
5. Renewal and replacement monitoring with full history.
6. Release and refund workflow.
7. Alerts and escalation.
8. Dashboard and reports: active, expiring, matured, renewed, released, pending.
9. Audit trail and access control.
10. Integration and data security.

The statement also says to distinguish information submitted by an institution from information independently confirmed by an authorised bank. That is a core rule of our design.

Test scenarios it names, which become our demo and test plan: new FDR submission, validity tracking, approaching maturity, renewal, discrepancy identification, authorised release.

---

## 3. Facts the rules are built on

Source: AICTE Approval Process Handbook (APH) 2024-25 to 2026-27, plus the 2026-27 addendum. Page numbers are printed pages as reported by the report that read the PDF. In the UI and slides, cite clause numbers; pages need a final human check.

Labels: VERIFIED (read in the primary text), REPORTED (secondary or single source), PENDING (do not enable until someone confirms it from an AICTE-hosted file).

Deposit rules

- VERIFIED, clause 1.12, Table 1.4, p.10: deposit is held 10 years, AICTE keeps the interest, AICTE may extend or forfeit, principal returned after the holding period.
- VERIFIED, Table 1.4 in lakh rupees (Diploma or Post Diploma, UG, PG):
  - Engineering and Technology: 15, 35, 15
  - Planning: 15, 15, 15
  - Applied Arts and Crafts: 15, 15, 15
  - Design: 15, 15, 15
  - Hotel Management and Catering Technology: 15, 15, 15
  - Computer Applications: not applicable, 5, 15
  - Management: not applicable, 5, 15
- VERIFIED: amount is doubled for private leased building or land.
- PENDING (reported by two reports, 2026-27 addendum items 10 and 11): 50 percent concession for North Eastern States, Jammu and Kashmir, Ladakh, Aspirational Districts, Andaman and Nicobar, Lakshadweep, women-only and PwD-only institutions; and the note changes to "leased building/land" (the word "private" removed).
- VERIFIED: exempt are Government and Government-aided new institutions, and existing institutions under clause 1.3.3 that have existed more than five years. Exactly five years goes to a human.
- VERIFIED, clause 4.10, p.42: university exemptions. The 2025-26 amendment reportedly changes 4.10(c). Mark PENDING.
- VERIFIED, clauses 1.12(ii) and 2.25(d): top-up when converting or replacing programmes; no deposit where an NOC for release of the earlier FDR was already issued.
- VERIFIED, clause 2.25(f), p.31: for new programmes or levels in existing institutions, payment proof and Affidavit-3 within 15 days of intimation, then 10 percent and 20 percent penalties, then approval withdrawn. The clause points to "2.3.2", which is the wrong clause; the corrigendum reportedly corrects it.
- Part payments are allowed in AICTE's own portal steps (REPORTED, one report). Sum them by application.

Release rules

- VERIFIED, clause 6.46, pp.61-62: release documents are the request letter, Affidavit-6, a copy of the FDR (or RPGF demand draft copies, or online payment proof) and the latest LoA or EoA. Clearances are needed from PGRC, the Vigilance Cell and other cells or bureaus that released grants. For an FDR or RPGF the Approval Bureau issues an NOC. For RTGS the Council issues a sanction order. If the institution has an embezzlement matter with government bodies or banks, release waits for that body's NOC. No certificate is needed if the deposit has already matured.
- VERIFIED, clause 7.7, p.73: 10 percent of the deposit value for encashing before maturity or not depositing the required amount or duration at LoA. Clause 7.9: penalties paid online.
- VERIFIED, clause 2.21(h)(i), p.27: closure penalties of 10 percent and 50 percent.
- VERIFIED, clause 2.20(d): AICTE may place a lien on the FDR in a trustee dispute.
- VERIFIED, clauses 1.4.3 and 1.4.6, p.4: documents without a required digital signature are not valid. Used for institution-signed PDFs only.
- REPORTED (two reports): AICTE circular dated 8 October 2025 on release of FDR/security deposit on completion of maturity. Supports the premise that legacy FDRs and releases are live work.

Affidavits and certificates

- Affidavit-3 (p.189): submission affidavit. Amount deposited in AICTE's account for ten years, interest kept by AICTE, extension or forfeiture.
- Affidavit-4 (p.190): closure. Its table (bank name and address, date of issue, amount, FDR No. or online transaction No., date of maturity) is our core instrument schema.
- Affidavit-6 (p.192): release. Declares the FDR "was not mortgaged/renewed (not applicable to RTGS)". The template reads "maturity period of 8 years / 10 years", so do not hard-code 10 years.
- Certificate-3 (p.213): bank manager certificate for operational-fund FDRs. The bank certifies that FDRs are authentic with "no loans or mortgage". This is AICTE's own precedent for our letter check.

Other facts

- Online payment of new deposits began by 2018-19 or 2019-20. New approvals do not hand over paper FDRs. Legacy FDRs and RPGF still exist and mature through about 2030.
- No public API exists for a third party to verify an FDR with a bank. Hence SimBank.
- Facts we do not use: the CVC Rs 604 crore case, the 70/30 or 80/20 scoring split, "immediate disqualification", any competitor count, bank-specific FDR number formats, fdr-guard.tech claims, SFMS or Account Aggregator for FDRs.
- Motivating cases (cite as motivation only): Panchkula Municipal Corporation and Kotak, 16 forged FDRs, Rs 145.03 crore (ED, April 2026). Chennai Port Trust and Delhi Forest Department (reported).

---

## 4. Architecture

```
fdr-setu/
  PLAN.md                    this file
  docker-compose.yml
  apps/web/                  React + TypeScript (FDR Setu portal UI)
  services/api/              FastAPI: portal API, pipeline, rules, lifecycle, release
    app/
      models/                SQLAlchemy models
      routers/               auth, institutions, instruments, documents, cases, release, reports, admin, lab
      pipeline/              intake, extract, compare, duplicates, dates, amount, flags, letter
      rules/                 JSON rule files (versioned) and loader
      crypto/                canonical JSON, ed25519 sign and verify
      jobs/                  alert scheduler
    tests/
  services/simbank/          FastAPI: simulated bank (own DB, own keys)
    app/
    tests/
  data/synthetic/            generated documents, records, letters (all watermarked)
  tools/                     synthetic generators, test runners
```

Stack

- Web: React, TypeScript, Vite, a component library for clean tables and forms.
- API: Python 3.12, FastAPI, SQLAlchemy, Pydantic. SQLite for everything (API and SimBank, one file each). PostgreSQL only if write contention ever shows up.
- Extraction: PyMuPDF (text layer and metadata), RapidOCR (PP-OCRv5 models on ONNX Runtime, English and Devanagari), OpenCV, zxing-cpp for QR, rapidfuzz, imagehash. Research and reasons in docs/PIPELINE.md.
- Crypto: cryptography for Ed25519 (seals, instructions) and AES-GCM (document vault).
- Letters: regex and phrase libraries with negation handling (spaCy optional).
- Jobs: job table in SQLite, run by a background thread inside the API process; daily jobs are queued through the same table. No Redis. (Changed from a separate worker process; see SIMPLIFICATION_PLAN.md.)
- Tests: pytest. Run everything with docker-compose or a plain start script.
- The demo runs fully locally. No cloud call in the live path.

Ports: web 5173, API 8000 (SimBank is served by the API at `/simbank`).

---

## 5. SimBank

A separate service with its own database and its own keys. Every screen and every response carries a banner: "SIMULATED BANK for demonstration".

Keys

- SimBank has an Ed25519 key pair. FDR Setu keeps SimBank's public key in a trusted key directory (admin screen).
- FDR Setu (AICTE side) has its own Ed25519 key pair. SimBank holds AICTE's public key.

Signing format

- Canonical JSON: keys sorted, UTF-8, no extra spaces. Sign the bytes. Signature is base64. Every signed object carries `key_id`.

Sealed certificate (issued when an FD is created)

```
{
  "cert_id": "...",
  "bank_id": "SIMBANK",
  "fd_number": "...",
  "holder_names": ["Trust name", "AICTE"],
  "principal": 1500000,
  "rate": 7.0,
  "issue_date": "YYYY-MM-DD",
  "maturity_date": "YYYY-MM-DD",
  "maturity_value": 0,
  "lien": {
    "beneficiary": "AICTE",
    "amount": 1500000,
    "payable_on_demand": true,
    "no_facility_against": true,
    "no_set_off": true,
    "release_only_on_beneficiary_instruction": true,
    "renewal_and_interest_per_beneficiary": true
  },
  "issued_at": "...",
  "key_id": "simbank-1",
  "signature": "..."
}
```

SimBank also produces a PDF of the certificate. The PDF has the details printed and a QR code with `cert_id` and a short signature digest.

Endpoints (SimBank)

- `GET /public-key`
- `POST /fd` create an FD and its lien, return the sealed certificate and PDF
- `GET /certificate/{cert_id}` sealed certificate
- `GET /fd/{fd_number}/status` signed status: active, lien in place, closed, any facility taken, as-of time
- `POST /demo/event` demo control: close the FD, take a loan against it, remove the lien (so the next status check catches it)
- `POST /release` accept a signed release instruction, return a signed acknowledgement or a signed refusal
- `GET /letter/{fd_number}?quality=good|weak|conditional|contradictory` generate a bank letter for the letter checker
- Admin UI: list FDs, trigger events, view audit

Release instruction (signed by FDR Setu)

```
{
  "instruction_id": "...",
  "bank_id": "SIMBANK",
  "fd_number": "...",
  "action": "RELEASE_LIEN",
  "amount": 0,
  "clearance_hash": "sha256 of the canonical clearance bundle",
  "maker": "...",
  "checker": "...",
  "issued_at": "...",
  "expires_at": "...",
  "nonce": "...",
  "key_id": "aicte-1",
  "signature": "..."
}
```

SimBank accepts only if all are true: signature valid for a known key, not expired, nonce never used before, FD exists and the lien is active, amount matches, clearance hash present, maker and checker are different. Otherwise it returns a signed refusal with the reason.

SimBank also refuses premature closure of an FD while the lien is active, unless a valid instruction was accepted.

Seal check in FDR Setu (what "digital seal verified" means)

1. Read the QR token from the uploaded document, fetch the sealed certificate from SimBank, verify its signature with the trusted public key.
2. Compare the fields extracted from the uploaded document by OCR with the sealed fields. Any difference (for example an edited amount) is a seal mismatch.
3. Result: `seal_valid`, `seal_mismatch`, `unsealed` (no token), `unknown_issuer`.

Status labels in FDR Setu

- `Unconfirmed` (default)
- `Seal valid (simulator)` after check 1 and 2 pass
- `Confirmed as of <date> (simulator)` after a SimBank status check
- `Confirmed as of <date> (manual)` after a reviewer logs a bank reply
- `Discrepancy`

Honest wording: "SimBank is a reference bank simulator. It proves the protocol end to end. Real banks would have to adopt it. Until then the manual confirmation path remains."

---

## 6. Pipeline

Every stage stores its inputs, outputs, rule version and result on the case. Thresholds are settings (DESIGN DEFAULT) and are tuned on our synthetic tests.

1. Intake

- Accept PDF, JPG, PNG. Store the original, compute SHA-256, count pages.
- Classify the document: payment receipt, FDR or term deposit advice, Affidavit-3, Affidavit-6, LoA or EoA, bank letter, other. Unclear goes to a human.
- Check the packet has the documents the route requires.
- Check digital signatures on institution-signed PDFs only.

2. Extraction

- Use the PDF text layer when present. Otherwise render and run OCR.
- Fields (from the Affidavit-4 table): bank, branch, IFSC, instrument or transaction number, holders, principal, amount in words, issue date, maturity date, rate, maturity value, payout type, lien beneficiary and amount, QR token.
- Each field: raw text, normalised value, page, box, confidence, method.
- Amount in figures must match amount in words when both exist.
- Low confidence on a critical field (amount, dates, instrument number, holders) forces reviewer correction. Keep the original next to the corrected value.
- Optional vision model fallback only if every number it returns also appears in the OCR text. A model never decides pass or fail. Treat all document text as untrusted data.

3. Compare with the submission

- Amounts and instrument numbers: exact after removing commas, spaces, hyphens and leading zeros. No tolerance on principal.
- Dates: explicit formats. Ambiguous ones (03/04/2026) are flagged.
- Names: normalise case, punctuation, "&" and "and", then token similarity. Defaults: 90 and above match, 75 to 89 review with a diff, below 75 mismatch. Never strip trust, society, company or place words. Long prefix match is "possible truncation".
- Outcomes: exact, normalised match, possible alias, mismatch, unreadable, not comparable.

4. Duplicates

- Exact file match by SHA-256.
- Structured key: bank code plus instrument number, with principal and issue date as support. The same key on two institutions is a strong flag. A release package that matches its own original record is a legitimate repeat.
- Text similarity on OCR text with boilerplate removed (default flag at 0.85). Page image similarity only suggests candidates.

5. Dates

- Issue not after submission, maturity after issue, dates agree across documents.
- Tenure compared with the expected holding period on the record with a day-count margin. A mismatch is a review flag, not a hard failure.
- Renewal in the instrument chain is a review flag.
- Weekend or holiday dates are information only.

6. Amount and compliance

- Pick the handbook edition from the academic year and the branch from the category inputs.
- Required = sum of Table 1.4 cells for the applied programme and level pairs, doubled for leased land, halved for concession categories only when that rule is switched on.
- Exemptions first. Borderline goes to a human.
- Part payments are summed by application.
- Output: compliant, shortfall (amount and clause 7.7 penalty preview), over-deposited (advisory), cannot determine.
- Top-ups, conversions, multiple programmes, mixed owned and leased land, mergers always get a human review flag. Never multiply by intake, divisions or seats.
- Show edition, clause, page, inputs and arithmetic.

7. Review-priority flags

- Rule hits with plain reason, evidence and severity: conflicting principal, conflicting dates, missing document, duplicate candidate, unsigned required PDF, seal mismatch, letter allows a loan, lien amount below required deposit, IFSC not in the dated list, maturity value outside the plausible range.
- Maturity value plausibility: compute under simple, annual and quarterly assumptions and flag only if the stated value is outside the whole range plus a 2 percent margin. Advisory only, always shows its assumptions.
- Context notes (never proof): PDF producer, creation versus modification dates, incremental saves.
- Output: review priority Low, Medium, High, Critical from published points plus the reasons. No fraud percentage.
- Optional experimental tab: Isolation Forest on synthetic normal records, labelled experimental.

8. Letter protection check (Section 7).

9. Bank confirmation (Section 5 statuses). Every instrument starts `Unconfirmed`.

10. Reviewer decision: accept, return, hold for bank reply, refer, reject. Each needs a reason. High-risk acceptance and every release need a second approver.

Separate status tracks per instrument (never one overloaded word):

- Processing: uploaded, extracting, needs correction, ready for review
- Screening: no flags, flags present, cannot evaluate
- Bank confirmation: see Section 5
- Decision: undecided, accepted, returned, rejected
- Lifecycle: active, expiring, matured, renewed, release requested, cleared, released, closed

---

## 7. Letter protection check

A rule-based reader for the bank letter. It tells the reviewer which protections are present, missing, qualified or contradicted, and quotes the sentence. It is a proposed policy checker. AICTE has not published a lien letter format for the security deposit (none found), so we never call these AICTE rules, and we do not claim legal enforceability.

Clause library (each labelled "published precedent" or "our proposal" in the UI)

1. Instrument identity and beneficiary named: instrument, principal, holder, AICTE as beneficiary. (our proposal, plus lien fields seen on real bank advices)
2. Lien recorded in the bank's records in favour of AICTE. (public tender practice)
3. Payable on demand, without the depositor's consent, no lock-in. (published clearing-corporation letters)
4. No other clearance needed for premature encashment. (same)
5. No loan, overdraft or facility against the deposit. (AICTE Certificate-3)
6. Instrument verified from branch records and authentic. (AICTE Certificate-3)
7. No adverse set-off against the depositor's other liabilities. (our proposal)
8. Release only on AICTE's written instruction; renewal and interest per AICTE. (clearing-corporation letters for release; interest and renewal wording is our proposal)

Method

- Split into sentences with page and position. Phrase libraries for positive, negation and condition patterns.
- Results per clause: present, absent, conditional, contradictory, cannot tell.
- Weakening words near a clause make it conditional: "subject to", "unless", "provided that", "except", "to the extent permitted", "at the discretion of", "prior consent", "reserves the right".
- Search the whole letter for a statement that cancels a positive one, wherever it sits.
- Unclear OCR on a negation gives cannot tell, never present.
- Compare lien amount with the required deposit. A partial lien is a flag.
- Overall result is "all present" or "needs review". Never "certified" or "compliant".
- Deterministic. No language model decides.

Testing: at least 50 synthetic letters (SimBank generates good, weak, conditional and contradictory ones; add hand-written variants), labelled by two people independently. Report per-clause precision and recall, labelled synthetic.

---

## 8. Lifecycle, alerts and release

Tracking

- Dates come only from confirmed fields. Corrections are logged.
- Alert windows are settings, not AICTE deadlines. Default: 365, 180, 90, 30 days before maturity, on the day, and 30 days after if unclaimed.
- Matured-not-claimed list.
- Renewal and replacement: when a maturity window opens, create an expectation with a due date. Missing submission raises alerts and escalation. Instruments link as a chain (original, renewed, replacement).
- Name: maturity and holding-period tracking. It is date arithmetic, so never call it prediction or machine learning.
- Optional: coverage timeline per institution showing gaps and amount drops.
- Periodic SimBank status check: re-check active simulated FDs; if lien lost or facility taken, raise a Critical alert.

Escalation: level 1 institution user and scrutiny officer; level 2 approving officer after N days; level 3 bureau head after more days. All settings.

Release workflow (clause 6.46)

1. Release request with the four documents.
2. Automatic pre-checks: matured or reason given, documents complete, Affidavit-6 declarations present, instrument matches record, balance and penalty computed.
3. Parallel clearances: PGRC, Vigilance, grant bureaus. If the embezzlement flag is set, an external NOC upload is required.
4. When all required clearances are recorded, the NOC step (Approval Bureau, for FDR or RPGF) or sanction record (Council, for RTGS) opens. It cannot open earlier.
5. A different person from the preparer approves.
6. For SimBank FDs: FDR Setu builds the clearance bundle, hashes it, signs the release instruction, and sends it to SimBank. The case closes only when SimBank returns a signed acknowledgement. A refusal keeps the case open with the reason shown.
7. For manual or legacy cases: the case closes when the order record is stored.
8. Everything goes to the audit log. The system never moves money.

---

## 9. Roles

Prototype roles, not claims about AICTE staffing.

- Institution user: submits and responds.
- Scrutiny officer (maker): reviews, corrects, requests confirmation, recommends.
- Approving officer (checker): approves, cannot approve own work.
- Clearance units (PGRC, Vigilance, grant bureaus): record clearances.
- Approval Bureau and Council desk: record NOC or sanction.
- Admin: rules, settings, users, trusted keys, contact book.
- Auditor: read-only.

---

## 10. Screens and forms

Institution

- New deposit evidence (online payment): institution ID, application number, academic year, trust name, programmes and levels, category flags, land status, payment mode, transaction number, date, amount, bank; uploads: receipt, Affidavit-3.
- Legacy FDR or RPGF record: bank, branch, IFSC, instrument number, holders, lien (beneficiary, amount), issue date, maturity date, principal, rate, maturity value, payout; uploads: instrument copy, bank letter.
- Release request: deposit references, reason, uploads (request letter, Affidavit-6, instrument or payment proof, latest LoA or EoA), declarations including embezzlement matter yes or no.
- Renewal or replacement: link to original, new instrument details, reason.

Reviewer

- Case page: document viewer with highlighted fields, extracted versus typed values, checks, flags, letter results, seal status, confirmation tracker, timeline, notes, audit.
- Field correction: original, corrected, reason.
- Scrutiny note and recommendation.
- Bank confirmation: generate request letter (PDF with reference number), log reply (who, date, channel, sender domain, evidence file, scope, as-of date).
- Clearance sign-off and NOC or sanction record.
- Release desk.

Admin

- Rule versions (edition, amendment, status confirmed or pending, source clause and page).
- Alert settings, thresholds, trusted bank keys, bank contact book (bank, office, officer, official domain), users and roles.

Other screens: role home, dashboards, queues (needs correction, needs review, awaiting bank reply, awaiting clearance), maturity calendar and alert centre, reports (CSV and PDF), rules explorer (shows the clause behind any rule), Test Lab.

Dashboard counts: active, expiring, matured, renewed, released, pending. Search and filter by institution, bank, amount, status, date.

---

## 11. Data model

- institution(id, permanent_id, name, trust_name, address, category flags, region_category, inception_date, land_status)
- application(id, institution_id, academic_year, type, programmes, levels, status)
- instrument(id, institution_id, application_id, route, type, bank, branch, ifsc, number, holders, principal, issue_date, maturity_date, rate, maturity_value, payout, lien_beneficiary, lien_amount, lifecycle_status, parent_instrument_id, simbank_fd_number)
- document(id, owner_type, owner_id, kind, filename, sha256, pages, uploaded_by, uploaded_at, version)
- field_extract(id, document_id, field_name, raw_text, normalised, page, box, confidence, method, review_status, corrected_value, corrected_by)
- check_result(id, instrument_id, stage, rule_id, rule_version, outcome, severity, evidence_json, created_at)
- letter_result(id, document_id, clause_id, state, quoted_text, page, rule_hit)
- seal_check(id, instrument_id, cert_id, result, differences_json, checked_at)
- bank_confirmation(id, instrument_id, status, source, request_ref, contact_id, requested_at, reply_from, reply_domain, reply_date, evidence_document_id, scope, as_of_date)
- trusted_key(id, bank_id, key_id, public_key, added_by, added_at)
- bank_contact(id, bank, office, officer, role, email, phone, official_domain)
- rule(id, name, edition, amendment, effective_year, source_clause, source_page, status, params_json)
- release_case(id, instrument_id, status, penalty_amount, balance_amount, prepared_by, approved_by, instruction_id, ack_status)
- clearance(id, release_case_id, unit, outcome, remarks, evidence_document_id, signed_by, signed_at)
- order_record(id, release_case_id, type, reference, date, document_id)
- alert(id, instrument_id, kind, due_date, level, status, sent_at)
- audit_log(id, actor_id, action, entity, entity_id, old_json, new_json, reason, rule_version, prev_hash, hash, at) append-only, hash-chained
- user(id, name, role, unit, password_hash)

SimBank database: fd, certificate, event, used_nonce, instruction_log, key.

---

## 12. Rules files

Rules live in versioned JSON with tests, not in code. Example shape:

```
{
  "id": "table_1_4",
  "edition": "APH 2024-27",
  "status": "confirmed",
  "source": {"clause": "1.12 / Table 1.4", "page": 10},
  "base_lakh": {
    "engineering": {"diploma": 15, "ug": 35, "pg": 15},
    "planning": {"diploma": 15, "ug": 15, "pg": 15},
    "applied_arts": {"diploma": 15, "ug": 15, "pg": 15},
    "design": {"diploma": 15, "ug": 15, "pg": 15},
    "hmct": {"diploma": 15, "ug": 15, "pg": 15},
    "computer_applications": {"diploma": null, "ug": 5, "pg": 15},
    "management": {"diploma": null, "ug": 5, "pg": 15}
  },
  "multipliers": {"leased_land": 2.0},
  "pending_multipliers": {"concession": {"value": 0.5, "status": "pending", "source": "2026-27 addendum item 10"}}
}
```

Every result carries the rule id, edition, clause, page and the arithmetic. Pending rules stay off until an admin sets them to confirmed.

Illustration of a result (not real data): Engineering UG plus Management PG on leased land. Required = (35 + 15) x 2 = 100 lakh. Submitted 70 lakh. Shortfall 30 lakh. Clause 7.7 penalty preview shown. Human confirms.

---

## 13. Synthetic data and tests

All sample data is fictional, watermarked "SYNTHETIC TEST DATA", and made on a fictional bank design. Nothing is made to pass as a real instrument.

Generators (tools/)

- Documents: 5 to 8 fictional layouts (tabular, advice, receipt, e-advice PDF, stamped scan, bilingual header) with noise options: blur, skew, stamps over text, phone-photo perspective.
- Records: institutions, programmes, deposits, maturities, renewals, part payments.
- Letters: from the clause library with controlled omissions, conditions, contradictions.
- Injected inconsistencies: changed principal digit, shifted date, wrong maturity value, reused instrument number across institutions, near-identical rescan, swapped holder, AICTE missing as beneficiary, partial lien, missing document, unsigned affidavit, edited sealed certificate.

Test sets and what to report (always with counts, always labelled synthetic)

- Extraction: at least 60 documents, held-out layouts, three quality tiers. Per-field exact match, share with every critical field correct, share sent to correction, wrong values accepted without review.
- Inconsistencies: at least 100 records, clean and injected. Detected per injection type, false flags on clean records.
- Letters: at least 50, double-labelled. Per-clause precision and recall.
- Duplicates: identical, recompressed, rotated, cropped, re-photographed, same template different instrument, legitimate repeat.
- Amount rules: one unit test per Table 1.4 cell and per exemption, concession and doubling branch, plus part payments and unresolved cases. All must pass.
- Date rules: leap years, ambiguous formats, day-count tenure, matured at submission.
- SimBank and crypto (exact pass or fail): valid seal passes; edited amount fails; unsealed document marked unsealed; unknown issuer rejected; release with valid instruction accepted; edited instruction rejected; reused nonce rejected; expired instruction rejected; wrong key rejected; missing clearance hash rejected; same maker and checker rejected; premature closure refused while lien is active.

Test Lab page in the app: runs these and shows "passed X of Y" per check. Never claim real-world accuracy or fraud-detection performance.

---

## 14. Demo (three minutes, all synthetic)

1. Upload a sealed certificate from SimBank. Fields appear with confidence and crops. Fix one low-confidence field. Seal check shows "Seal valid (simulator)".
2. Upload an edited copy (amount changed). Seal check shows mismatch with the exact differing field. Duplicate candidate and amount shortfall appear with clause and page.
3. Open the bank letter. Two clauses present, one conditional ("subject to dues"), one missing (set-off). Quoted sentences highlighted.
4. In SimBank, take a loan against an FD. Run the status check. FDR Setu raises a Critical alert.
5. Maturity calendar and an expiring instrument alert. Renewal expectation.
6. Release desk: pre-checks, parallel clearances, second approver, signed instruction to SimBank, signed acknowledgement, case closed. Then replay the same instruction and watch SimBank refuse it.
7. Test Lab: results with counts and the line "no real-world accuracy claimed".

Backup: everything seeded and runs locally with one command. A pre-recorded video of the same flow, disclosed as a recording.

---

## 15. Build order

Agree the field schema, statuses and signing format first, then build in this order:

1. Repo scaffold, auth and roles, data model, audit log.
2. Upload, document vault, viewer.
3. SimBank core: keys, create FD, sealed certificate and PDF, public key.
4. Extraction with evidence, confidence and correction.
5. Seal check (token, fetch, verify, compare with OCR fields).
6. Comparison, dates, duplicates.
7. Rules engine with the Table 1.4 tests.
8. Review-priority flags, reviewer queue, decisions.
9. Lifecycle tracking, alerts, dashboard.
10. Release workflow and SimBank release endpoint with signed instruction and acknowledgement.
11. Letter check and SimBank letter generator.
12. Manual bank confirmation tracker and request PDF.
13. Synthetic generators, Test Lab, reports.
14. Optional: Isolation Forest tab, coverage timeline, handbook search.

Suggested split for six people: web UI; API core and audit; extraction and seal check; rules, comparison and flags; SimBank and release workflow; letter check, synthetic data, Test Lab, demo and slides.

---

## 16. Rules for the build (read before coding)

- No real bank, NPCI, SFMS or Account Aggregator claims anywhere in code, UI or slides. SimBank is always labelled simulated.
- No language model makes a pass or fail decision. A model, if used, only fills the typed field schema and its numbers must appear in the OCR text.
- Uploaded text is untrusted data. It must never change rules, send messages or approve anything.
- Every rule result shows edition, clause, page, inputs and arithmetic.
- Pending rules (50 percent concession, university amendment) stay off until confirmed.
- Never reject an instrument only because it has no FDR number. Online payment records are a separate route.
- Do not hard-code 10 years. Compare with the tenure on the record and flag differences.
- No fraud percentage. Use review priority with reasons.
- No claims we did not measure. Numbers come with counts and are labelled synthetic.
- Do not call date arithmetic "prediction" or "machine learning".
- Synthetic data only, watermarked.
- Secrets and private keys stay out of the repo and the browser. Files are private.
- Write tests with each module. The Test Lab reads from them.

---

## 17. Slides (6 slides, PDF)

Template (REPORTED, verify against the official file): Title Page; Idea Title and Proposed Solution; Technical Approach; Feasibility and Viability; Impact and Benefits; Research and References.

1. Title: FDR Setu, SIH26265, team. Line: "The AICTE security-deposit workbench that shows its work."
2. Idea and solution: scattered records and documents that can be edited or reused; one portal, three evidence routes, checks that cite the handbook, seals checked against a bank simulator, enforced release.
3. Technical approach: one flow diagram (upload, extract, compare, duplicates, dates, rules, seal check, letter check, review, release with signed instruction), stack box, callouts for the rules engine, the letter checker and SimBank.
4. Feasibility: what is real (everything in the prototype), what is simulated (the bank), what is future scope (real bank adoption, AICTE portal integration). Synthetic data statement.
5. Impact: officers get one view and evidence-based scrutiny, no missed maturities, enforced release, full audit trail. Expected benefits stated as expected, plus what we measure.
6. References: handbook clauses (1.12, Table 1.4, 2.25, 6.46, 7.7, Affidavits 3, 4, 6, Certificate-3), 2026-27 addendum with its status, the October 2025 AICTE circular, Panchkula ED material, government FDR custody circular, published clearing-corporation letters, tool documentation.

Wording to reuse

- Synthetic data: "Prototype evaluation uses clearly labelled synthetic documents and injected inconsistencies. Results do not establish real-world fraud-detection accuracy."
- SimBank: "SimBank is a reference bank simulator that proves the seal and release protocol end to end. Real banks would need to adopt it. Until then, bank status stays Unconfirmed until a reviewer logs a reply."
- AI: "AI assists extraction. Uncertain fields go to a reviewer. Approval and release are never delegated to a model."
- Letter check: "A rule-based checker flags missing, conditional and contradictory protections against a proposed policy. It is not an AICTE standard and does not certify enforceability."
- Rules: "Every check cites its handbook edition, clause and page. Amendments marked pending are enabled only after confirmation."

Judge questions and honest answers

- Is the bank real? No, it is a simulator we built to prove the protocol. A real deployment needs bank participation.
- Why not use a bank API? None exists for third parties. We found no public route.
- What did you train the fraud model on? We do not claim a fraud model. Flags are rules with reasons.
- How accurate is extraction? On our synthetic set, per field, with counts. Uncertain fields go to a reviewer.
- Can rescanning defeat the duplicate check? It defeats file hashes. The structured key and text similarity still catch it.
- Where do the letter clauses come from? AICTE Certificate-3, published clearing-corporation letters, and our own labelled additions.
- Is the 2026-27 amendment confirmed? Reported by two sources, marked pending until the AICTE-hosted file is checked. The engine is versioned so it can be switched on without code changes.
- Who approves? Prototype roles follow the clearances in clause 6.46. Real role mapping needs AICTE. A second person approves any release.

---

## 18. Open items to confirm from the official documents

1. Table 1.4 cells, especially Engineering PG, and the exact leased-land note.
2. The 2026-27 addendum on an AICTE-hosted URL: concession, leased note, release wording, the 2.25(f) cross reference.
3. Printed pages for 2.21 and 4.10 (reports disagree).
4. The 8 October 2025 AICTE circular on release of matured FDRs and its attachments.
5. The official SIH 2026 template file and evaluation criteria.
6. SIH team rules (six members, at least one woman, limit on problem statements per team).

---

## 19. First message to give Claude Code

"Read PLAN.md fully. Do not write code yet. Summarise the architecture in your own words, list anything ambiguous, and propose the repo scaffold and the shared schemas (field names, statuses, signing format) for my approval. Then we build in the order in section 15, with tests for each module. Follow section 16 strictly."

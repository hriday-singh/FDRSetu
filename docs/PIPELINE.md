# Pipeline

Two pipelines: the document pipeline that turns an upload into checked evidence, and the CI pipeline that keeps the code honest. Stage rules come from PLAN.md section 6; this file covers how each stage runs.

---

## 1. Document pipeline

```mermaid
flowchart TD
  A[Upload] --> B{PDF with text layer?}
  B -- yes --> C[PyMuPDF text + word boxes]
  B -- no --> D[Render page at 300 DPI<br/>or load image]
  D --> E[OpenCV clean-up<br/>deskew, perspective, denoise]
  E --> F[RapidOCR<br/>PP-OCRv5 detect + recognise]
  C --> G[Field parser<br/>anchors, regex, layout]
  F --> G
  A --> Q[zxing-cpp QR read]
  G --> H{critical field confidence ok?}
  H -- no --> R[Reviewer correction queue]
  H -- yes --> K[Checks: compare, duplicates, dates, amount, flags, letter]
  R --> K
  Q --> S[Seal check against SimBank]
  K --> T[Case ready for review]
  S --> T
```

Runs as background jobs inside the API process. Each stage writes `check_result` rows with stage, rule id, rule version, outcome, severity and evidence.

### Stage 1: Intake (API, synchronous)

- Check type by magic bytes (PDF, JPEG, PNG), size and page caps.
- SHA-256 on original bytes, page count, encrypt to vault.
- Exact duplicate by SHA-256 is flagged immediately.
- Queue `extract_document`.

### Stage 2: Classify and extract (background job)

1. Text layer: PyMuPDF `get_text("words")` gives words with boxes. If a page has fewer than ~20 words or the text is garbage, treat that page as a scan.
2. Scan path: render at 300 DPI, OpenCV deskew (min-area-rect on text mask), four-point perspective fix for phone photos, light denoise. Then RapidOCR.
3. QR: zxing-cpp on the page image. Token goes to the seal check.
4. Classify the document by keyword anchors (for example "Affidavit", "Term Deposit", "Letter of Approval", "Receipt") with a score. Below threshold: "other", reviewer picks.
5. Field parser: find label anchors ("FDR No", "Principal", "Date of Maturity", "IFSC"), take the value to the right or below by box geometry, then normalise:
   - Amounts: Indian grouping, `Rs`, `₹`, `/-`; amount in words parsed and compared with figures.
   - Dates: explicit formats only; `03/04/2026` style is flagged ambiguous.
   - IFSC: `^[A-Z]{4}0[A-Z0-9]{6}$`.
6. Field confidence = lowest OCR line score among the words used, reduced when the parse needed a fallback pattern. Text-layer fields get confidence 1.0 with method `text_layer`.
7. Low confidence on amount, dates, instrument number or holders sends the case to the correction queue.

### Stages 3 to 7: Checks (background job, pure functions)

| Stage | Tools | Notes |
|---|---|---|
| Compare | rapidfuzz `token_sort_ratio` | 90+ match, 75 to 89 review, below 75 mismatch. No tolerance on amounts. |
| Duplicates | SQL on (bank, number), rapidfuzz on boilerplate-stripped text, imagehash pHash | Image hash only suggests candidates |
| Dates | stdlib `datetime` | Tenure vs record, ambiguous formats, matured at submission |
| Amount | rules JSON + loader | Shows edition, clause, page, arithmetic |
| Flags | rule list with points | Review priority Low to Critical, never a fraud percentage |

### Stage 8: Letter check

Sentences split with page and box, phrase libraries for positive, negation and condition patterns, whole-letter contradiction search. Deterministic, no model. Unclear OCR near a negation gives "cannot tell".

### Stage 9: Bank confirmation

- Seal check: QR token, fetch sealed certificate from SimBank, verify Ed25519, compare sealed fields with extracted fields. Results: `seal_valid`, `seal_mismatch`, `unsealed`, `unknown_issuer`.
- Status check: signed status from SimBank.
- Manual: reviewer logs a bank reply.

### Stage 10: Reviewer decision

Human only. Reason required. Second approver for high-priority acceptance and every release.

---

## 2. OCR research and choice

What the documents look like: bank FDR advices, receipts, affidavits, letters. Mostly key-value layouts, some tables, stamps over text, phone photos, bilingual headers (English plus Hindi). Must run on a CPU laptop, offline, on Windows and Linux.

| Option | Good | Problem for us |
|---|---|---|
| PaddleOCR (PaddlePaddle runtime) | Accurate PP-OCRv5 models, Devanagari support | Heavy framework install, platform friction on Windows, more than we need |
| **RapidOCR** | Same PP-OCRv5 models converted to ONNX, runs on ONNX Runtime, small install, fast on CPU, Devanagari recogniser in rapidocr 3.5+ | Devanagari only in the mobile model size |
| Tesseract | Mature, everywhere | Weak on phone photos and stamps; needs a system binary |
| EasyOCR | Simple API | PyTorch weight, reported currency-symbol errors on financial documents |
| docTR | Fast | Latin-focused, PyTorch or TF dependency |
| Surya | Strong layout handling | Slow on CPU, model weights carry commercial-use limits |
| Docling | Good layout and table export | PyTorch stack, built for long-document conversion, not key-value fields |
| PaddleOCR-VL (0.9B) | Best page-level accuracy of the group | Needs a GPU to be practical |

Choice

- Primary: PyMuPDF text layer, then RapidOCR (`rapidocr>=3.5`, `onnxruntime`) with PP-OCRv5 English and Devanagari recognisers. This is the same model family PLAN.md picked, without the Paddle framework.
- Image prep: `opencv-python-headless`.
- QR: `zxing-cpp` (more reliable than OpenCV's QR detector on skewed scans).
- Tesseract fallback dropped. RapidOCR covers the same ground; add it back only if a test layout shows RapidOCR failing where Tesseract passes.
- Optional fallback: PaddleOCR-VL on a GPU machine, off by default. Same rule as PLAN.md: every number it returns must also appear in the OCR text, and it never decides pass or fail.
- To confirm on our synthetic set before locking: per-field accuracy on the three quality tiers, CPU seconds per page, and Hindi header handling. PaddleOCR's wiki mentions a newer PP-OCRv6 with faster CPU inference; re-check the RapidOCR model list when the build starts.

---

## 3. CI pipeline

GitHub Actions on every pull request. Never applies migrations.

```mermaid
flowchart LR
  PR[Pull request] --> W[web job]
  PR --> P[api job]
  PR --> S[simbank job]
  W --> W1[npm ci] --> W2[eslint + prettier --check] --> W3[tsc --noEmit] --> W4[vitest run]
  P --> P1[uv sync] --> P2[ruff check + ruff format --check] --> P3[mypy] --> P4[pytest]
  S --> S1[uv sync] --> S2[ruff + mypy] --> S3[pytest]
  W4 & P4 & S3 --> OK[All green = mergeable]
```

- API and SimBank tests run on temporary SQLite files and the synthetic fixtures. OCR tests use RapidOCR on CPU with the models cached between runs.
- An OpenAPI drift check: generate the schema, regenerate `apps/web/src/api/schema.d.ts`, fail if it differs from the committed file.
- Pre-commit (Husky + lint-staged at the repo root): Prettier and ESLint on staged web files, ruff on staged Python files.

---

## 4. Dev loop

1. Change a rule or stage.
2. Run its unit tests.
3. Rerun the stage on the synthetic set from the Test Lab and compare counts with the last run.
4. Open a PR; CI runs the rest.

Sources for the OCR research: RapidOCR model list (rapidai.github.io/RapidOCRDocs), PaddleOCR docs and wiki (paddleocr.ai, github.com/PaddlePaddle/PaddleOCR), open-source OCR comparisons from codesota.com and imagetotable.ai (vendor-adjacent, treat their numbers as rough).

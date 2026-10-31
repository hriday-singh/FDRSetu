# Frontend Architecture and View Specifications

This directory contains the view specifications, layout structures, and custom component contracts for the FDR Setu web portal.

## Overview

FDR Setu provides an interface for three primary user roles:
1. Institution representatives submitting security deposit records, payment proofs, and release applications.
2. Scrutiny and approving officers validating documents against handbook clauses, checking simulated bank seals, and issuing release clearances.
3. Bureau administrators and auditors reviewing compliance, managing rule revisions, and monitoring alert pipelines.

The interface adheres to an uncluttered, document-style aesthetic:
- Off-white canvas (`#FBFBFA` or `#FFFFFF`) with crisp structural borders (`1px solid #EAEAEA`).
- Typographic hierarchy powered by `Geist Sans` for clean data display and `Geist Mono` for financial figures, dates, and identifier codes.
- Zero unnecessary decorations, zero gaudy gradients, and zero bloated explanatory cards. Actions, statuses, and validations are self-explanatory through direct labeling and clean visual cues.
- Bespoke, non-generic primitives designed specifically for statutory compliance workflows (specialized date range selectors with 10-year handbook presets, segmented time inputs, keyboard-first searchable dropdowns, and Indian currency formatters).

---

## Document Index

| Document | Subject | Target Views and Routes |
|---|---|---|
| [01_DESIGN_SYSTEM_AND_PRIMITIVES.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/01_DESIGN_SYSTEM_AND_PRIMITIVES.md) | Visual tokens, palette, and custom components | Design tokens, Date Selector, Time Selector, Searchable Select, Rupee Input, Bounding Box Overlay |
| [02_APP_SHELL_AND_AUTHENTICATION.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/02_APP_SHELL_AND_AUTHENTICATION.md) | Shell navigation, role context, login | `/login`, persistent navigation bar, simulation watermark badge |
| [03_ROLE_DASHBOARDS_AND_WORKLISTS.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/03_ROLE_DASHBOARDS_AND_WORKLISTS.md) | Home workspaces, queues, and registries | `/`, `/queues/:queue`, `/instruments` |
| [04_INSTITUTION_SUBMISSION_FLOWS.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/04_INSTITUTION_SUBMISSION_FLOWS.md) | Deposit submission workflows | `/submit/online`, `/submit/legacy`, `/submit/renewal/:id` |
| [05_CASE_SCRUTINY_WORKBENCH.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/05_CASE_SCRUTINY_WORKBENCH.md) | Officer scrutiny and evidence comparison | `/cases/:id` (Dual-pane PDF viewer, OCR bounding boxes, rule validation) |
| [06_INSTITUTIONS_AND_CALENDAR.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/06_INSTITUTIONS_AND_CALENDAR.md) | Profile records and alert scheduling | `/institutions/:id`, `/calendar` |
| [07_RELEASE_AND_REFUND_DESK.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/07_RELEASE_AND_REFUND_DESK.md) | Release applications and multi-unit clearance | `/release/new`, `/release-desk` |
| [08_ADMIN_AND_TEST_LAB.md](file:///C:/Users/clash/Desktop/Codes/Web%20apps/FDRSetu/docs/frontend/08_ADMIN_AND_TEST_LAB.md) | Rule management, bank keys, and synthetic lab | `/rules`, `/admin/*`, `/test-lab` |
| [API_GUIDE_FOR_DESIGNERS.md](API_GUIDE_FOR_DESIGNERS.md) | Roles, status vocabularies, data formatting, screen-to-endpoint map, required states | All views |
| [API_REFERENCE.md](API_REFERENCE.md) | Generated endpoint and schema reference with raw OpenAPI JSON per schema | All views |

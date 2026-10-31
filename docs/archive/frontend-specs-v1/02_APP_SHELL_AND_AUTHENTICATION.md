# App Shell, Navigation, and Authentication Views

This document defines the overarching page layout, responsive shell navigation, role switching mechanics, and the authentication views for FDR Setu.

## 1. App Shell Architecture

The application layout utilizes an asymmetric split shell designed for sustained administrative review and rapid data verification.

### Layout Wireframe (Desktop: `>= 1024px`)

```
+----------------------------------------------------------------------------------------------------+
| [Logo] FDR SETU   | Global Search (Ctrl+K)        | [SimBank Indicator]  | Role: Officer | User | v|
+----------------------------------------------------------------------------------------------------+
| SIDEBAR (240px)   | MAIN CONTENT AREA (Flex-1)                                                     |
|                   |                                                                                |
| Overview          | Page Title & Action Bar                                                        |
| - Dashboard       | +----------------------------------------------------------------------------+ |
|                   | |                                                                            | |
| Operations        | |                                                                            | |
| - Submissions     | |                                                                            | |
| - Triage Queues   | |                                                                            | |
| - Case Scrutiny   | |                                                                            | |
| - Release Desk    | |                                                                            | |
|                   | |                                                                            | |
| Registers         | |                                                                            | |
| - Instruments     | |                                                                            | |
| - Institutions    | |                                                                            | |
| - Calendar        | |                                                                            | |
|                   | |                                                                            | |
| Governance        | |                                                                            | |
| - Rule Handbook   | |                                                                            | |
| - Audit Trail     | |                                                                            | |
| - Admin & Keys    | |                                                                            | |
| - Synthetic Lab   | +----------------------------------------------------------------------------+ |
+----------------------------------------------------------------------------------------------------+
```

### Layout Specifications

1. **Top Navigation Bar (`height: 56px`)**:
   - Left: Portal mark `FDR SETU` in `Geist Sans` semi-bold with subtitle `AICTE Regulation Bureau`.
   - Center: Quick command trigger (`Ctrl+K` / `Cmd+K`) displaying a search dialog for instant jumps to Institution IDs, Application Numbers, or FDR Numbers.
   - Right section:
     - **SimBank Indicator Badge**: A persistent pale blue pill badge reading `SIMULATED BANK CONNECTED (Port 8001)` to remind the user that bank verifications route to the local simulated service.
     - **Active Role & Unit Badge**: Displays current access context (for example, `Scrutiny Officer | North-West Region`).
     - **User Menu**: Dropdown providing session details, theme token inspector, and sign-out action.

2. **Sidebar (`width: 240px`, Collapsible to `64px`)**:
   - Fixed position on desktop, off-canvas slide-out on mobile (`< 1024px`).
   - Grouped sections:
     - *Overview*: Dashboard
     - *Operations*: New Deposit Submissions, Triage Queues (with live numerical badges for pending items), Release Desk.
     - *Registers*: Master Instrument Directory, Institutions, Maturity Calendar.
     - *Governance*: Rules Explorer (APH Clauses), Audit Trail, Administrative Console, Test Lab.
   - Active route indicated by a 2px left border in `#111111` and a subtle surface tint (`#F1F0EC`). No bright or saturated backgrounds.

3. **Mobile Responsive Behavior (`< 1024px`)**:
   - Sidebar collapses into a top-left hamburger menu.
   - Global command bar compresses into a single search icon button.
   - Bottom quick-action bar provides instant access to Queues, Submissions, and Search.

---

## 2. Authentication View (`/login`)

The sign-in interface is focused strictly on credential verification and role context. It eliminates decorative illustrations, promotional copy, and unnecessary cards.

### Layout Wireframe (`/login`)

```
+-------------------------------------------------------------------------------+
|                                                                               |
|                                [ AICTE EMBLEM ]                               |
|                                    FDR SETU                                   |
|                      Security Deposit & Guarantee Portal                      |
|                                                                               |
|                  +-----------------------------------------+                  |
|                  | Official Access Portal                  |                  |
|                  |                                         |                  |
|                  | Role Category                           |                  |
|                  | [ Institution User | AICTE Officer ]    |                  |
|                  |                                         |                  |
|                  | Official Email or Permanent ID          |                  |
|                  | [ institute.1-987654@aicte-india.org  ] |                  |
|                  |                                         |                  |
|                  | Password                                |                  |
|                  | [ ******************                 ]  |                  |
|                  |                                         |                  |
|                  | [ Sign In to Portal                   ] |                  |
|                  |                                         |                  |
|                  | Demo Quick Switch (Evaluation Mode):    |                  |
|                  | [ Fill as Institution ]                 |                  |
|                  | [ Fill as Scrutiny Officer ]            |                  |
|                  | [ Fill as Approving Officer ]           |                  |
|                  | [ Fill as Bureau Administrator ]        |                  |
|                  +-----------------------------------------+                  |
|                                                                               |
|             Statutory compliance system for SIH 2026 problem SIH26265         |
+-------------------------------------------------------------------------------+
```

### Component Details
- **Role Category Segmented Switch**:
  - `Institution User`: Prompts for AICTE Permanent Institute ID or Registered Email.
  - `AICTE Officer`: Prompts for Official Staff ID / NIC Email address.
- **Demo Quick Switch Buttons**:
  - In evaluation mode, four compact buttons populate synthetic credentials instantly, allowing judges and reviewers to test different role permissions without manual typing.
- **Security Notice**: A single line in muted typography noting that all actions are hash-chained in the append-only audit trail.

---

## 3. Role-Based Navigation Matrix

The navigation bar dynamically adapts to the authenticated role. Permissions are strictly enforced by the API, and the interface hides inaccessible options to maintain a clutter-free view.

| Navigation Item | Route | Institution | Scrutiny Officer | Approving Officer | Admin / Auditor |
|---|---|:---:|:---:|:---:|:---:|
| Dashboard | `/` | Yes (Self) | Yes | Yes | Yes |
| Online Deposit Submission | `/submit/online` | Yes | View only | View only | View only |
| Legacy FDR Submission | `/submit/legacy` | Yes | View only | View only | View only |
| Renewal Submission | `/submit/renewal/:id` | Yes | View only | View only | View only |
| Release Request | `/release/new` | Yes | View only | View only | View only |
| Triage Queues | `/queues/:queue` | No | Yes | Yes | Yes |
| Case Scrutiny | `/cases/:id` | View status | Review & Edit | Review & Approve | View audit |
| Master Instruments | `/instruments` | Self only | Yes | Yes | Yes |
| Institution Profile | `/institutions/:id` | Self only | Yes | Yes | Yes |
| Maturity Calendar | `/calendar` | Self alerts | Yes | Yes | Yes |
| Release Desk | `/release-desk` | No | Yes | Yes | Yes |
| Rules Explorer | `/rules` | Yes | Yes | Yes | Yes |
| Administrative Console | `/admin/*` | No | No | No | Yes |
| Test Lab | `/test-lab` | No | No | No | Yes |

---

## 4. Persistent Notification and Alert Toast System

Notifications appear in the bottom-right corner as flat, compact cards with a `1px solid #EAEAEA` border.
- **Success Toast**: Indicates successful record registration, signed instruction dispatch, or document upload completion.
- **Discrepancy Toast**: Alerts officers when an OCR extraction value contradicts a typed submission value or handbook clause.
- **SimBank Event Toast**: Pops up when SimBank returns a signed certificate or a signed release acknowledgement.

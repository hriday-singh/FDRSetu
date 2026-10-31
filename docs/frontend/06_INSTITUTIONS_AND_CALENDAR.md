# Institutions Directory and Maturity Calendar Views

This document defines the institution profile view with its 10-year statutory coverage timeline, alongside the bureau maturity calendar and alert centre.

## 1. Institution 360 Profile View (`/institutions/:id`)

The institution view consolidates statutory compliance history, active deposits, historical renewals, and approval applications into a unified profile.

### Layout Wireframe (`/institutions/:id`)

```
+----------------------------------------------------------------------------------------------------+
| Institution Profile: Apex Institute of Engineering & Technology                                   |
| Permanent ID: 1-4829104 | Inception: 2014 (12 Years Old - Existing Institution Clause 1.3.3)      |
+----------------------------------------------------------------------------------------------------+
| INSTITUTION PROFILE & REGULATORY STATUS                                                            |
| Trust Name: Apex Education Foundation               Land Ownership: Leased (2.0x Multiplier)       |
| State & Region: Maharashtra (Western Region)        Category Flags: None (General)                 |
| Approved Programmes: Engineering (UG), MCA (PG)     Total Required Security Deposit: ₹ 40,00,000   |
| Current Held Deposit: ₹ 40,00,000                   Compliance Status: [ FULLY COMPLIANT ]         |
+----------------------------------------------------------------------------------------------------+
| 10-YEAR STATUTORY COVERAGE TIMELINE (2016 to 2026)                                                 |
| 2016       2018       2020       2022       2024       2026       2028       2030       2034   |
| [=================== Instrument SBI-FD-2016-8812 ===================]                              |
|                                                     [========== Instrument SBI-FD-2024-9182 ======]|
| Continuous Coverage: Verified (No Gaps Detected)                                                   |
+----------------------------------------------------------------------------------------------------+
| DEPOSIT INSTRUMENT REGISTER                                                                        |
| FDR / Trans No.  | Bank Name       | Principal    | Maturity Date | Chain Lineage   | Status       |
|------------------+-----------------+--------------+---------------+-----------------+--------------|
| SBI-FD-2024-9182 | State Bank Ind  | ₹ 35,00,000  | 14 Apr 2034   | Parent: 2016-88 | [Active]     |
| PNB-FD-2024-1102 | Punjab Nat Bank | ₹  5,00,000  | 01 Jun 2034   | New Application | [Active]     |
| SBI-FD-2016-8812 | State Bank Ind  | ₹ 35,00,000  | 14 Apr 2024   | Root Instrument | [Renewed]    |
+----------------------------------------------------------------------------------------------------+
| LINKED APPROVAL APPLICATIONS                                                                       |
| Application No.      | Academic Year | Programme & Level    | Required Deposit | Status            |
|----------------------+---------------+----------------------+------------------+-------------------|
| AICTE-APP-2024-0012  | 2024-2025     | Engineering (UG)     | ₹ 35,00,000      | Approved          |
| AICTE-APP-2024-0013  | 2024-2025     | MCA (PG)             | ₹  5,00,000      | Approved          |
+----------------------------------------------------------------------------------------------------+
```

### Coverage Timeline Component
- **Visual Gaps Alert**: If an instrument matured in 2024 and its replacement was not issued until three months later, the timeline renders an amber hatched gap labeled `Coverage Gap: 92 Days`.
- **Lineage Hover**: Clicking or hovering over an instrument bar highlights its predecessor and successor instruments in the chain.

---

## 2. Maturity Calendar and Alert Centre (`/calendar`)

The maturity calendar provides proactive surveillance of all security deposits maturing across the country, organized into standard advance notification windows.

### Alert Schedule Configuration
AICTE regulations require advance notice before a deposit matures:
1. **90 Days Prior**: First advance alert issued to institution and regional office.
2. **60 Days Prior**: Second notification requesting submission of renewal or release paperwork.
3. **30 Days Prior**: Urgent escalation notice; flagged in the bureau priority triage queue.
4. **15 Days Prior**: Critical notice warning of statutory default under APH Clause 1.12.
5. **Maturity Date**: Instrument transitions to `Matured` status.

### Layout Wireframe (`/calendar`)

```
+----------------------------------------------------------------------------------------------------+
| Maturity Surveillance & Alert Centre                                    [ Month View | List View ] |
+----------------------------------------------------------------------------------------------------+
| ADVANCE ALERT TILES                                                                                |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
| | 90-Day Window      | | 60-Day Window      | | 30-Day Window      | | Matured (Unresolved)|      |
| | 42 Instruments     | | 18 Instruments     | | 07 Instruments     | | 03 Instruments     |      |
| | ₹ 6.30 Crore       | | ₹ 2.70 Crore       | | ₹ 1.05 Crore       | | Action Required    |      |
| +--------------------+ +--------------------+ +--------------------+ +--------------------+       |
+----------------------------------------------------------------------------------------------------+
| CALENDAR VIEW (October 2026)                                            [ < Previous ] [ Next > ]  |
+----------------------------------------------------------------------------------------------------+
| Mon          | Tue          | Wed          | Thu          | Fri          | Sat          | Sun      |
|--------------+--------------+--------------+--------------+--------------+--------------+----------|
| 28           | 29           | 30           | 01           | 02           | 03           | 04       |
|              |              |              | [1] Maturing |              |              |          |
|--------------+--------------+--------------+--------------+--------------+--------------+----------|
| 05           | 06           | 07           | 08           | 09           | 10           | 11       |
|              |              |              |              | [2] Maturing |              |          |
|--------------+--------------+--------------+--------------+--------------+--------------+----------|
| 12           | 13           | 14           | 15           | 16           | 17           | 18       |
|              |              | [3] Maturing |              |              |              |          |
|--------------+--------------+--------------+--------------+--------------+--------------+----------|
| 19           | 20           | 21           | 22           | 23           | 24           | 25       |
|              |              |              |              | [1] Maturing |              |          |
|--------------+--------------+--------------+--------------+--------------+--------------+----------|
| 26           | 27           | 28           | 29           | 30           | 31           | 01       |
|              |              |              |              |              | [2] Maturing |          |
+----------------------------------------------------------------------------------------------------+
| SELECTED DATE: 31 OCTOBER 2026 (2 Instruments Maturing)                                            |
| 1. Modern Polytechnic | PNB-FD-2016-9921 | ₹ 15,00,000 | Status: Renewal Linked (Case CS-8819)      |
| 2. Zenith Institute   | SBI-FD-2016-0182 | ₹ 35,00,000 | Status: Unaddressed (Alert Level: CRITICAL)|
+----------------------------------------------------------------------------------------------------+
```

### Table View (List Alternative)
Users can toggle from the monthly calendar grid to a filterable list view:
- Filters: Issuing Bank, AICTE Region, Tenure Type (Online vs Legacy), Alert Level.
- Quick Actions: `[ Send Manual Notice ]`, `[ View Case ]`, `[ Link Renewal ]`.
- Export: Download monthly maturity forecast in CSV or structured PDF format.

# FDR Setu API & Frontend Integration Matrix

This table inventories every endpoint exposed by the FDR Setu FastAPI backend (`services/api`), its access control role requirements, schemas, the UI screen that uses it, and its integration status.

## Status Legend
- **wired**: Fully connected to the real backend via `src/api/client.ts` or React Query hooks.
- **mocked**: Currently uses synthetic client-side stubs / mock data.
- **missing in UI**: Endpoint exists in the backend but has no frontend consumer.
- **missing in API**: UI requires this endpoint but backend does not provide it.

---

| Method | Path | Roles Allowed | Request Schema | Response Schema | Screen / Feature | Status |
|---|---|---|---|---|---|---|
| POST | `/api/v1/auth/login` | Any (Public) | `LoginIn` | `TokenOut` | `LoginView` | wired |
| POST | `/api/v1/auth/refresh` | Any (Cookie) | None | `TokenOut` | Client / Auth Context | wired |
| POST | `/api/v1/auth/logout` | Any | None | `ok` | App Shell | wired |
| GET | `/api/v1/auth/me` | Any Authenticated | None | `app__schemas__auth__UserOut` | App Shell / User Profile | wired |
| GET | `/api/v1/health` | Any | None | `ok` | Monitoring / Health | wired |
| GET | `/api/v1/dashboard/counts` | Scoped (All roles) | None | `dict[str, int]` | `DashboardView` | wired |
| GET | `/api/v1/instruments` | Scoped (All roles) | None (Query filters) | `Page_InstrumentOut_` | `InstrumentsView`, `CalendarView` | wired |
| POST | `/api/v1/instruments` | Institution | `InstrumentIn` | `InstrumentOut` | `SubmitLegacyView`, `SubmitOnlineView` | wired |
| GET | `/api/v1/instruments/{id}` | Scoped (All roles) | None | `InstrumentOut` | `CaseScrutinyView` | wired |
| GET | `/api/v1/instruments/{id}/chain` | Scoped (All roles) | None | `list[InstrumentOut]` | `CaseScrutinyView` (Lineage) | wired |
| POST | `/api/v1/instruments/{id}/renewal` | Institution | `RenewalIn` | `InstrumentOut` | `SubmitRenewalView` | wired |
| POST | `/api/v1/instruments/{id}/bank-status` | Scrutiny, Approver, Admin | None | `dict` | `CaseScrutinyView` | wired |
| POST | `/api/v1/instruments/{id}/seal-check` | Scrutiny, Approver, Admin | None | `dict` | `CaseScrutinyView` | wired |
| POST | `/api/v1/instruments/{id}/confirmation-request` | Scrutiny, Approver | `ConfirmationRequestIn` | `ConfirmationOut` | `CaseScrutinyView` | wired |
| POST | `/api/v1/instruments/{id}/confirmation-reply` | Scrutiny, Approver | `ConfirmationReplyIn` | `ConfirmationOut` | `CaseScrutinyView` | wired |
| GET | `/api/v1/confirmations/{id}/pdf` | Scrutiny, Approver, Admin | None | `application/pdf` | `CaseScrutinyView` | wired |
| GET | `/api/v1/cases/{instrument_id}` | Scoped (All roles) | None | `CaseOut` | `CaseScrutinyView` | wired |
| POST | `/api/v1/cases/{instrument_id}/checks` | Scrutiny, Approver | None | `dict` | `CaseScrutinyView` | wired |
| POST | `/api/v1/cases/{instrument_id}/fields/{field_name}/correct` | Scrutiny | `CorrectionIn` | `dict` | `CaseScrutinyView` | wired |
| POST | `/api/v1/cases/{instrument_id}/notes` | Scrutiny, Approver, Clearance, Bureau, Council, Admin | `NoteIn` | `NoteOut` | `CaseScrutinyView` | wired |
| POST | `/api/v1/cases/{instrument_id}/decision` | Scrutiny | `DecisionIn` | `DecisionOut` | `CaseScrutinyView` | wired |
| POST | `/api/v1/cases/{instrument_id}/approve` | Approver | `ApproveIn` | `DecisionOut` | `CaseScrutinyView` | wired |
| GET | `/api/v1/cases/{instrument_id}/timeline` | Scoped (All roles) | None | `list[dict]` | `CaseScrutinyView` | wired |
| GET | `/api/v1/queues/{name}` | Scrutiny, Approver, Admin, Auditor | None (Query filters) | `Page_InstrumentOut_` | `QueuesView` | wired |
| GET | `/api/v1/alerts` | Scoped (All roles) | None (Query filters) | `Page_AlertOut_` | `DashboardView`, Alerts Drawer | wired |
| POST | `/api/v1/alerts/{id}/ack` | Any Authenticated | None | `AlertOut` | Alerts Drawer | wired |
| POST | `/api/v1/documents` | Any Authenticated | Multipart Form | `UploadOut` | File Upload Dialogs | wired |
| GET | `/api/v1/documents/{id}` | Scoped (All roles) | None | `DocumentOut` | Document Viewer | wired |
| GET | `/api/v1/documents/{id}/file` | Scoped (All roles) | None | File Stream | Document Viewer | wired |
| GET | `/api/v1/documents/{id}/pages/{page}.png` | Scoped (All roles) | None | `image/png` | Document Page Viewer | wired |
| GET | `/api/v1/institutions` | Admin, Scrutiny, Approver, Auditor | None (Query filters) | `Page_InstitutionOut_` | `InstitutionProfileView` | wired |
| POST | `/api/v1/institutions` | Admin | `InstitutionIn` | `InstitutionOut` | `InstitutionProfileView` | wired |
| GET | `/api/v1/institutions/{id}` | Scoped (All roles) | None | `InstitutionOut` | `InstitutionProfileView` | wired |
| GET | `/api/v1/applications` | Scoped (All roles) | None (Query filters) | `Page_ApplicationOut_` | `SubmitLegacyView` | wired |
| POST | `/api/v1/applications` | Institution | `ApplicationIn` | `ApplicationOut` | `SubmitLegacyView` | wired |
| GET | `/api/v1/applications/{id}` | Scoped (All roles) | None | `ApplicationOut` | `SubmitLegacyView` | wired |
| GET | `/api/v1/release` | Scoped (All roles) | None (Query filters) | `Page_ReleaseOut_` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release` | Institution | `ReleaseIn` | `ReleaseOut` | `ReleaseNewView` | wired |
| GET | `/api/v1/release/{case_id}` | Scoped (All roles) | None | `ReleaseDetailOut` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/prechecks` | Scrutiny, Approver, Admin | None | `dict` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/clearances` | Clearance desks | `ClearanceIn` | `ClearanceOut` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/order` | Scrutiny, Approver, Bureau | `OrderIn` | `OrderOut` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/approve` | Approver, Council | `ApproveIn` | `dict` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/send` | Approver, Council, Admin | None | `dict` | `ReleaseDeskView` | wired |
| POST | `/api/v1/release/{case_id}/replay` | Admin (Demo) | None | `ReplayOut` | `ReleaseDeskView` | wired |
| GET | `/api/v1/release/{case_id}/order-pdf` | Scoped (All roles) | None | `application/pdf` | `ReleaseDeskView` | wired |
| GET | `/api/v1/public-key` | Any | None | `dict` | Trust Center | wired |
| GET | `/api/v1/rules` | Any Authenticated | None | `list[RuleOut]` | `RulesExplorerView` | wired |
| GET | `/api/v1/rules/{id}` | Any Authenticated | None | `RuleOut` | `RulesExplorerView` | wired |
| POST | `/api/v1/rules/{id}/status` | Admin | `RuleStatusIn` | `RuleOut` | `RulesExplorerView` | wired |
| GET | `/api/v1/admin/settings` | Admin, Auditor | None | `AppSettings` | `AdminConsoleView` | wired |
| PUT | `/api/v1/admin/settings` | Admin | `AppSettingsPatch` | `AppSettings` | `AdminConsoleView` | wired |
| GET | `/api/v1/admin/trusted-keys` | Admin, Auditor | None | `list[TrustedKeyOut]` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/trusted-keys` | Admin | `TrustedKeyIn` | `TrustedKeyOut` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/trusted-keys/{key_pk}/revoke` | Admin | `ReasonIn` | `dict` | `AdminConsoleView` | wired |
| GET | `/api/v1/admin/bank-contacts` | Admin, Scrutiny, Approver, Auditor | None | `list[BankContactOut]` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/bank-contacts` | Admin | `BankContactIn` | `BankContactOut` | `AdminConsoleView` | wired |
| PUT | `/api/v1/admin/bank-contacts/{id}` | Admin | `BankContactIn` | `BankContactOut` | `AdminConsoleView` | wired |
| GET | `/api/v1/admin/users` | Admin | None | `list[app__schemas__admin__UserOut]` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/users` | Admin | `UserIn` | `app__schemas__admin__UserOut` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/users/{id}/activate` | Admin | None | `app__schemas__admin__UserOut` | `AdminConsoleView` | wired |
| POST | `/api/v1/admin/users/{id}/deactivate` | Admin | None | `app__schemas__admin__UserOut` | `AdminConsoleView` | wired |
| GET | `/api/v1/reports/{name}` | Scoped (All roles) | None (format=csv/pdf) | File Stream | `AdminConsoleView`, Reports | wired |
| POST | `/api/v1/lab/run` | Admin | None | `LabRunOut` | `TestLabView` | wired |
| GET | `/api/v1/lab/results` | Admin, Auditor, Approver | None (Query run_id) | `LabResultsOut` | `TestLabView` | wired |

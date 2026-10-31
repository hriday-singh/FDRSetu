# FDR Setu API reference (v0.1.0)

Generated from `services/api/openapi.json` by `services/api/tools/openapi_to_md.py`. Do not edit by hand; regenerate after API changes.

- Base URL: `http://localhost:8000/api/v1` (local). Interactive docs: `http://localhost:8000/docs`.
- Auth: `Authorization: Bearer <access_token>` on every endpoint marked 🔒; the refresh token lives in an httpOnly cookie and is rotated by `POST /auth/refresh`.
- 64 operations, 77 schemas.

## Endpoints

### admin

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/admin/bank-contacts` 🔒 | List Contacts | — | — | 200 [BankContactOut](#bankcontactout)[] |
| POST | `/api/v1/admin/bank-contacts` 🔒 | Add Contact | — | [BankContactIn](#bankcontactin) (application/json) | 201 [BankContactOut](#bankcontactout) |
| PUT | `/api/v1/admin/bank-contacts/{contact_id}` 🔒 | Update Contact | `contact_id`* (path: integer) | [BankContactIn](#bankcontactin) (application/json) | 200 [BankContactOut](#bankcontactout) |
| GET | `/api/v1/admin/settings` 🔒 | Get Settings | — | — | 200 [AppSettings](#appsettings) |
| PUT | `/api/v1/admin/settings` 🔒 | Update Settings | — | [AppSettingsPatch](#appsettingspatch) (application/json) | 200 [AppSettings](#appsettings) |
| GET | `/api/v1/admin/trusted-keys` 🔒 | List Keys | — | — | 200 [TrustedKeyOut](#trustedkeyout)[] |
| POST | `/api/v1/admin/trusted-keys` 🔒 | Add Key | — | [TrustedKeyIn](#trustedkeyin) (application/json) | 201 [TrustedKeyOut](#trustedkeyout) |
| POST | `/api/v1/admin/trusted-keys/{key_pk}/revoke` 🔒 | Revoke Key | `key_pk`* (path: integer) | [ReasonIn](#reasonin) (application/json) | 200 [TrustedKeyOut](#trustedkeyout) |
| GET | `/api/v1/admin/users` 🔒 | List Users | — | — | 200 [app__schemas__admin__UserOut](#app__schemas__admin__userout)[] |
| POST | `/api/v1/admin/users` 🔒 | Create User | — | [UserIn](#userin) (application/json) | 201 [app__schemas__admin__UserOut](#app__schemas__admin__userout) |
| POST | `/api/v1/admin/users/{user_id}/activate` 🔒 | Activate User | `user_id`* (path: integer) | [ReasonIn](#reasonin) (application/json) | 200 [app__schemas__admin__UserOut](#app__schemas__admin__userout) |
| POST | `/api/v1/admin/users/{user_id}/deactivate` 🔒 | Deactivate User | `user_id`* (path: integer) | [ReasonIn](#reasonin) (application/json) | 200 [app__schemas__admin__UserOut](#app__schemas__admin__userout) |
| GET | `/api/v1/rules` 🔒 | List Rules | — | — | 200 [RuleOut](#ruleout)[] |
| GET | `/api/v1/rules/{rule_id}` 🔒 | Get Rule | `rule_id`* (path: string) | — | 200 [RuleOut](#ruleout) |
| POST | `/api/v1/rules/{rule_id}/status` 🔒 | Set Rule Status | `rule_id`* (path: string) | [RuleStatusIn](#rulestatusin) (application/json) | 200 [RuleOut](#ruleout) |

### auth

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| POST | `/api/v1/auth/login` | Login | — | [LoginIn](#loginin) (application/json) | 200 [TokenOut](#tokenout) |
| POST | `/api/v1/auth/logout` | Logout | `refresh_token` (cookie: string \| null) | — | 204 (no body) |
| GET | `/api/v1/auth/me` 🔒 | Me | — | — | 200 [app__schemas__auth__UserOut](#app__schemas__auth__userout) |
| POST | `/api/v1/auth/refresh` | Refresh | `refresh_token` (cookie: string \| null) | — | 200 [TokenOut](#tokenout) |

### cases

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/cases/{instrument_id}` 🔒 | Get Case | `instrument_id`* (path: integer) | — | 200 [CaseOut](#caseout) |
| POST | `/api/v1/cases/{instrument_id}/approve` 🔒 | Approve | `instrument_id`* (path: integer) | [ApproveIn](#approvein) (application/json) | 200 [DecisionOut](#decisionout) |
| POST | `/api/v1/cases/{instrument_id}/checks` 🔒 | Rerun Checks | `instrument_id`* (path: integer) | — | 202 [JobsQueuedOut](#jobsqueuedout) |
| POST | `/api/v1/cases/{instrument_id}/decision` 🔒 | Decide | `instrument_id`* (path: integer) | [DecisionIn](#decisionin) (application/json) | 201 [DecisionOut](#decisionout) |
| POST | `/api/v1/cases/{instrument_id}/fields/{field_name}/correct` 🔒 | Correct Field | `instrument_id`* (path: integer), `field_name`* (path: string) | [CorrectionIn](#correctionin) (application/json) | 200 [FieldExtractOut](#fieldextractout) |
| POST | `/api/v1/cases/{instrument_id}/notes` 🔒 | Add Note | `instrument_id`* (path: integer) | [NoteIn](#notein) (application/json) | 201 [NoteOut](#noteout) |
| GET | `/api/v1/cases/{instrument_id}/timeline` 🔒 | Timeline | `instrument_id`* (path: integer), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_AuditOut_](#page_auditout_) |
| POST | `/api/v1/instruments/{instrument_id}/seal-check` 🔒 | Seal Check | `instrument_id`* (path: integer) | — | 202 [JobsQueuedOut](#jobsqueuedout) |
| GET | `/api/v1/queues/{name}` 🔒 | Queue | `name`* (path: string), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_InstrumentOut_](#page_instrumentout_) |

### documents

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| POST | `/api/v1/documents` 🔒 | Upload | — | [Body_upload_api_v1_documents_post](#body_upload_api_v1_documents_post) (multipart/form-data) | 201 [UploadOut](#uploadout) |
| GET | `/api/v1/documents/{document_id}` 🔒 | Get Document | `document_id`* (path: integer) | — | 200 [DocumentOut](#documentout) |
| GET | `/api/v1/documents/{document_id}/file` 🔒 | Get File | `document_id`* (path: integer) | — | 200 any |
| GET | `/api/v1/documents/{document_id}/pages/{page}.png` 🔒 | Get Page | `document_id`* (path: integer), `page`* (path: integer) | — | 200 any |

### health

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/health` | Health | — | — | 200 map&lt;string, string&gt; |

### lifecycle

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/alerts` 🔒 | List Alerts | `status` (query: [AlertStatus](#alertstatus) \| null), `severity` (query: [Severity](#severity) \| null), `kind` (query: string \| null), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_AlertOut_](#page_alertout_) |
| POST | `/api/v1/alerts/{alert_id}/ack` 🔒 | Ack Alert | `alert_id`* (path: integer) | [ReasonIn](#reasonin) (application/json) | 200 [AlertOut](#alertout) |
| GET | `/api/v1/confirmations/{confirmation_id}/pdf` 🔒 | Confirmation Pdf | `confirmation_id`* (path: integer) | — | 200 any |
| GET | `/api/v1/dashboard/counts` 🔒 | Dashboard Counts | — | — | 200 map&lt;string, integer&gt; |
| POST | `/api/v1/instruments/{instrument_id}/bank-status` 🔒 | Bank Status | `instrument_id`* (path: integer) | — | 202 [JobsQueuedOut](#jobsqueuedout) |
| POST | `/api/v1/instruments/{instrument_id}/confirmation-reply` 🔒 | Confirmation Reply | `instrument_id`* (path: integer) | [ConfirmationReplyIn](#confirmationreplyin) (application/json) | 200 [ConfirmationOut](#confirmationout) |
| POST | `/api/v1/instruments/{instrument_id}/confirmation-request` 🔒 | Confirmation Request | `instrument_id`* (path: integer) | [ConfirmationRequestIn](#confirmationrequestin) (application/json) | 201 any |

### records

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/applications` 🔒 | List Applications | `institution_id` (query: integer \| null), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_ApplicationOut_](#page_applicationout_) |
| POST | `/api/v1/applications` 🔒 | Create Application | — | [ApplicationIn](#applicationin) (application/json) | 201 [ApplicationOut](#applicationout) |
| GET | `/api/v1/applications/{application_id}` 🔒 | Get Application | `application_id`* (path: integer) | — | 200 [ApplicationOut](#applicationout) |
| GET | `/api/v1/institutions` 🔒 | List Institutions | `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_InstitutionOut_](#page_institutionout_) |
| POST | `/api/v1/institutions` 🔒 | Create Institution | — | [InstitutionIn](#institutionin) (application/json) | 201 [InstitutionOut](#institutionout) |
| GET | `/api/v1/institutions/{institution_id}` 🔒 | Get Institution | `institution_id`* (path: integer) | — | 200 [InstitutionOut](#institutionout) |
| GET | `/api/v1/instruments` 🔒 | List Instruments | `institution_id` (query: integer \| null), `application_id` (query: integer \| null), `bank` (query: string \| null), `number` (query: string \| null), `route` (query: [Route](#route) \| null), `lifecycle_status` (query: [LifecycleStatus](#lifecyclestatus) \| null), `processing_status` (query: [ProcessingStatus](#processingstatus) \| null), `confirmation_status` (query: [ConfirmationStatus](#confirmationstatus) \| null), `decision_status` (query: [DecisionStatus](#decisionstatus) \| null), `min_principal` (query: integer \| null), `max_principal` (query: integer \| null), `maturity_from` (query: string (date) \| null), `maturity_to` (query: string (date) \| null), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_InstrumentOut_](#page_instrumentout_) |
| POST | `/api/v1/instruments` 🔒 | Create Instrument | — | [InstrumentIn](#instrumentin) (application/json) | 201 [InstrumentOut](#instrumentout) |
| GET | `/api/v1/instruments/{instrument_id}` 🔒 | Get Instrument | `instrument_id`* (path: integer) | — | 200 [InstrumentOut](#instrumentout) |
| GET | `/api/v1/instruments/{instrument_id}/chain` 🔒 | Get Chain | `instrument_id`* (path: integer) | — | 200 [InstrumentOut](#instrumentout)[] |
| POST | `/api/v1/instruments/{instrument_id}/renewal` 🔒 | Renew | `instrument_id`* (path: integer) | [RenewalIn](#renewalin) (application/json) | 201 [InstrumentOut](#instrumentout) |

### release

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/public-key` | Aicte Public Key | — | — | 200 map&lt;string, string&gt; |
| GET | `/api/v1/release` 🔒 | Listing | `status` (query: [ReleaseStatus](#releasestatus) \| null), `limit` (query: integer), `offset` (query: integer) | — | 200 [Page_ReleaseOut_](#page_releaseout_) |
| POST | `/api/v1/release` 🔒 | Create | — | [ReleaseIn](#releasein) (application/json) | 201 [ReleaseOut](#releaseout) |
| GET | `/api/v1/release/{case_id}` 🔒 | Detail | `case_id`* (path: integer) | — | 200 [ReleaseDetailOut](#releasedetailout) |
| POST | `/api/v1/release/{case_id}/approve` 🔒 | Approve | `case_id`* (path: integer) | [ReasonIn](#reasonin) (application/json) | 200 [ReleaseOut](#releaseout) |
| POST | `/api/v1/release/{case_id}/clearances` 🔒 | Clearance | `case_id`* (path: integer) | [ClearanceIn](#clearancein) (application/json) | 201 [ClearanceOut](#clearanceout) |
| POST | `/api/v1/release/{case_id}/order` 🔒 | Order | `case_id`* (path: integer) | [OrderIn](#orderin) (application/json) | 201 [OrderOut](#orderout) |
| POST | `/api/v1/release/{case_id}/prechecks` 🔒 | Prechecks | `case_id`* (path: integer) | — | 200 [ReleaseOut](#releaseout) |
| POST | `/api/v1/release/{case_id}/replay` 🔒 | Replay | `case_id`* (path: integer) | — | 200 [ReplayOut](#replayout) |
| POST | `/api/v1/release/{case_id}/send` 🔒 | Send | `case_id`* (path: integer) | — | 202 [JobsQueuedOut](#jobsqueuedout) |

### reports

| Method | Path | Summary | Query / path params | Body | Success |
|---|---|---|---|---|---|
| GET | `/api/v1/lab/results` 🔒 | Lab Results | `run_id` (query: integer \| null) | — | 200 [LabResultsOut](#labresultsout) |
| POST | `/api/v1/lab/run` 🔒 | Lab Run | — | — | 202 [LabRunOut](#labrunout) |
| GET | `/api/v1/reports/{name}` 🔒 | Report | `name`* (path: string), `format` (query: `csv` \| `pdf`) | — | 200 any |

## Error shape

Every error uses one envelope (`app/errors.py`). Validation failures are `422` with `code: VALIDATION_ERROR` and `details.fields: [{loc, msg, type}]`; rate limits are `429 RATE_LIMITED`.

```json
{"error": {"code": "FORBIDDEN", "message": "Not allowed for this role",
           "details": {}, "request_id": "..."}}
```

## Schemas

### AlertOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `instrument_id` | integer | yes |  | Instrument Id |
| `kind` | string | yes |  | Kind |
| `due_date` | string (date) | yes |  | Due Date |
| `level` | integer | yes |  | Level |
| `status` | string | yes |  | Status |
| `severity` | string | yes |  | Severity |
| `message` | string | yes |  | Message |
| `acked_by` | integer \| null | yes |  | Acked By |
| `acked_at` | string (date-time) \| null | yes |  | Acked At |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "kind": {
      "type": "string",
      "title": "Kind"
    },
    "due_date": {
      "type": "string",
      "format": "date",
      "title": "Due Date"
    },
    "level": {
      "type": "integer",
      "title": "Level"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "severity": {
      "type": "string",
      "title": "Severity"
    },
    "message": {
      "type": "string",
      "title": "Message"
    },
    "acked_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Acked By"
    },
    "acked_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Acked At"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "instrument_id",
    "kind",
    "due_date",
    "level",
    "status",
    "severity",
    "message",
    "acked_by",
    "acked_at",
    "created_at"
  ],
  "title": "AlertOut"
}
```

</details>

### AlertStatus

Enum: `open`, `acked`, `resolved`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "open",
    "acked",
    "resolved"
  ],
  "title": "AlertStatus"
}
```

</details>

### AppSettings

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `alert_windows_days` | integer[] | no | default: `[365, 180, 90, 30, 0]` | Alert Windows Days |
| `expiring_within_days` | integer | no | minimum: `0.0`, maximum: `3650.0`, default: `90` | Expiring Within Days |
| `renewal_window_days` | integer | no | minimum: `0.0`, maximum: `3650.0`, default: `90` | Renewal Window Days |
| `unclaimed_after_days` | integer | no | minimum: `0.0`, maximum: `3650.0`, default: `30` | Unclaimed After Days |
| `escalate_after_days` | integer[] | no | default: `[7, 21]` | Escalate After Days |
| `bank_status_sweep` | boolean | no | default: `True` | Bank Status Sweep |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "alert_windows_days": {
      "items": {
        "type": "integer",
        "maximum": 3650.0,
        "minimum": 0.0
      },
      "type": "array",
      "maxItems": 10,
      "minItems": 1,
      "title": "Alert Windows Days",
      "default": [
        365,
        180,
        90,
        30,
        0
      ]
    },
    "expiring_within_days": {
      "type": "integer",
      "maximum": 3650.0,
      "minimum": 0.0,
      "title": "Expiring Within Days",
      "default": 90
    },
    "renewal_window_days": {
      "type": "integer",
      "maximum": 3650.0,
      "minimum": 0.0,
      "title": "Renewal Window Days",
      "default": 90
    },
    "unclaimed_after_days": {
      "type": "integer",
      "maximum": 3650.0,
      "minimum": 0.0,
      "title": "Unclaimed After Days",
      "default": 30
    },
    "escalate_after_days": {
      "items": {
        "type": "integer",
        "maximum": 3650.0,
        "minimum": 0.0
      },
      "type": "array",
      "maxItems": 2,
      "minItems": 2,
      "title": "Escalate After Days",
      "default": [
        7,
        21
      ]
    },
    "bank_status_sweep": {
      "type": "boolean",
      "title": "Bank Status Sweep",
      "default": true
    }
  },
  "type": "object",
  "title": "AppSettings"
}
```

</details>

### AppSettingsPatch

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `alert_windows_days` | integer[] \| null | no |  | Alert Windows Days |
| `expiring_within_days` | integer \| null | no |  | Expiring Within Days |
| `renewal_window_days` | integer \| null | no |  | Renewal Window Days |
| `unclaimed_after_days` | integer \| null | no |  | Unclaimed After Days |
| `escalate_after_days` | integer[] \| null | no |  | Escalate After Days |
| `bank_status_sweep` | boolean \| null | no |  | Bank Status Sweep |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "alert_windows_days": {
      "anyOf": [
        {
          "items": {
            "type": "integer",
            "maximum": 3650.0,
            "minimum": 0.0
          },
          "type": "array",
          "maxItems": 10,
          "minItems": 1
        },
        {
          "type": "null"
        }
      ],
      "title": "Alert Windows Days"
    },
    "expiring_within_days": {
      "anyOf": [
        {
          "type": "integer",
          "maximum": 3650.0,
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Expiring Within Days"
    },
    "renewal_window_days": {
      "anyOf": [
        {
          "type": "integer",
          "maximum": 3650.0,
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Renewal Window Days"
    },
    "unclaimed_after_days": {
      "anyOf": [
        {
          "type": "integer",
          "maximum": 3650.0,
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Unclaimed After Days"
    },
    "escalate_after_days": {
      "anyOf": [
        {
          "items": {
            "type": "integer",
            "maximum": 3650.0,
            "minimum": 0.0
          },
          "type": "array",
          "maxItems": 2,
          "minItems": 2
        },
        {
          "type": "null"
        }
      ],
      "title": "Escalate After Days"
    },
    "bank_status_sweep": {
      "anyOf": [
        {
          "type": "boolean"
        },
        {
          "type": "null"
        }
      ],
      "title": "Bank Status Sweep"
    }
  },
  "type": "object",
  "title": "AppSettingsPatch"
}
```

</details>

### ApplicationIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `institution_id` | integer \| null | no |  | Institution Id |
| `academic_year` | string | yes | pattern: `^\d{4}-\d{2}$` | Academic Year |
| `type` | [ApplicationType](#applicationtype) | yes |  |  |
| `programmes` | [Programme](#programme)[] | yes |  | Programmes |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    },
    "academic_year": {
      "type": "string",
      "pattern": "^\\d{4}-\\d{2}$",
      "title": "Academic Year"
    },
    "type": {
      "$ref": "#/components/schemas/ApplicationType"
    },
    "programmes": {
      "items": {
        "$ref": "#/components/schemas/Programme"
      },
      "type": "array",
      "maxItems": 50,
      "minItems": 1,
      "title": "Programmes"
    }
  },
  "type": "object",
  "required": [
    "academic_year",
    "type",
    "programmes"
  ],
  "title": "ApplicationIn"
}
```

</details>

### ApplicationOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `institution_id` | integer | yes |  | Institution Id |
| `academic_year` | string | yes |  | Academic Year |
| `type` | string | yes |  | Type |
| `programmes` | [Programme](#programme)[] | yes |  | Programmes |
| `status` | string | yes |  | Status |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "institution_id": {
      "type": "integer",
      "title": "Institution Id"
    },
    "academic_year": {
      "type": "string",
      "title": "Academic Year"
    },
    "type": {
      "type": "string",
      "title": "Type"
    },
    "programmes": {
      "items": {
        "$ref": "#/components/schemas/Programme"
      },
      "type": "array",
      "title": "Programmes"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "institution_id",
    "academic_year",
    "type",
    "programmes",
    "status",
    "created_at"
  ],
  "title": "ApplicationOut"
}
```

</details>

### ApplicationType

Enum: `new_institution`, `new_programme`, `existing`, `conversion`, `top_up`, `merger`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "new_institution",
    "new_programme",
    "existing",
    "conversion",
    "top_up",
    "merger"
  ],
  "title": "ApplicationType"
}
```

</details>

### ApproveIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `approve` | boolean | yes |  | Approve |
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |
| `decision` | [Decision](#decision) \| null | no |  |  |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "approve": {
      "type": "boolean",
      "title": "Approve"
    },
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    },
    "decision": {
      "anyOf": [
        {
          "$ref": "#/components/schemas/Decision"
        },
        {
          "type": "null"
        }
      ]
    }
  },
  "type": "object",
  "required": [
    "approve",
    "reason"
  ],
  "title": "ApproveIn"
}
```

</details>

### AuditOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `actor_id` | integer \| null | yes |  | Actor Id |
| `action` | string | yes |  | Action |
| `entity` | string | yes |  | Entity |
| `entity_id` | string | yes |  | Entity Id |
| `old_json` | any | yes |  | Old Json |
| `new_json` | any | yes |  | New Json |
| `reason` | string \| null | yes |  | Reason |
| `rule_version` | string \| null | yes |  | Rule Version |
| `hash` | string | yes |  | Hash |
| `at` | string (date-time) | yes |  | At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "actor_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Actor Id"
    },
    "action": {
      "type": "string",
      "title": "Action"
    },
    "entity": {
      "type": "string",
      "title": "Entity"
    },
    "entity_id": {
      "type": "string",
      "title": "Entity Id"
    },
    "old_json": {
      "title": "Old Json"
    },
    "new_json": {
      "title": "New Json"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason"
    },
    "rule_version": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Rule Version"
    },
    "hash": {
      "type": "string",
      "title": "Hash"
    },
    "at": {
      "type": "string",
      "format": "date-time",
      "title": "At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "actor_id",
    "action",
    "entity",
    "entity_id",
    "old_json",
    "new_json",
    "reason",
    "rule_version",
    "hash",
    "at"
  ],
  "title": "AuditOut"
}
```

</details>

### BankContactIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `bank` | string | yes | minLength: `1`, maxLength: `200` | Bank |
| `office` | string \| null | no |  | Office |
| `officer` | string \| null | no |  | Officer |
| `role` | string \| null | no |  | Role |
| `email` | string \| null | no |  | Email |
| `phone` | string \| null | no |  | Phone |
| `official_domain` | string \| null | no |  | Official Domain |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "bank": {
      "type": "string",
      "maxLength": 200,
      "minLength": 1,
      "title": "Bank"
    },
    "office": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Office"
    },
    "officer": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Officer"
    },
    "role": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 100
        },
        {
          "type": "null"
        }
      ],
      "title": "Role"
    },
    "email": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 320,
          "pattern": "^[^@\\s]+@[^@\\s]+$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Email"
    },
    "phone": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 32
        },
        {
          "type": "null"
        }
      ],
      "title": "Phone"
    },
    "official_domain": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200,
          "pattern": "^[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Official Domain"
    }
  },
  "type": "object",
  "required": [
    "bank"
  ],
  "title": "BankContactIn"
}
```

</details>

### BankContactOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `bank` | string | yes |  | Bank |
| `office` | string \| null | yes |  | Office |
| `officer` | string \| null | yes |  | Officer |
| `role` | string \| null | yes |  | Role |
| `email` | string \| null | yes |  | Email |
| `phone` | string \| null | yes |  | Phone |
| `official_domain` | string \| null | yes |  | Official Domain |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "bank": {
      "type": "string",
      "title": "Bank"
    },
    "office": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Office"
    },
    "officer": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Officer"
    },
    "role": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Role"
    },
    "email": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Email"
    },
    "phone": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Phone"
    },
    "official_domain": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Official Domain"
    }
  },
  "type": "object",
  "required": [
    "id",
    "bank",
    "office",
    "officer",
    "role",
    "email",
    "phone",
    "official_domain"
  ],
  "title": "BankContactOut"
}
```

</details>

### Body_upload_api_v1_documents_post

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `file` | string | yes |  | File |
| `owner_type` | [OwnerType](#ownertype) | yes |  |  |
| `owner_id` | integer | yes |  | Owner Id |
| `kind` | [DocKind](#dockind) | yes |  |  |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "file": {
      "type": "string",
      "contentMediaType": "application/octet-stream",
      "title": "File"
    },
    "owner_type": {
      "$ref": "#/components/schemas/OwnerType"
    },
    "owner_id": {
      "type": "integer",
      "title": "Owner Id"
    },
    "kind": {
      "$ref": "#/components/schemas/DocKind"
    }
  },
  "type": "object",
  "required": [
    "file",
    "owner_type",
    "owner_id",
    "kind"
  ],
  "title": "Body_upload_api_v1_documents_post"
}
```

</details>

### CaseOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `instrument` | [InstrumentOut](#instrumentout) | yes |  |  |
| `documents` | [DocumentOut](#documentout)[] | yes |  | Documents |
| `fields` | [FieldExtractOut](#fieldextractout)[] | yes |  | Fields |
| `checks` | [CheckResultOut](#checkresultout)[] | yes |  | Checks |
| `seal_checks` | [SealCheckOut](#sealcheckout)[] | yes |  | Seal Checks |
| `letter_results` | [LetterResultOut](#letterresultout)[] | yes |  | Letter Results |
| `notes` | [NoteOut](#noteout)[] | yes |  | Notes |
| `decisions` | [DecisionOut](#decisionout)[] | yes |  | Decisions |
| `confirmations` | [ConfirmationOut](#confirmationout)[] | yes |  | Confirmations |
| `alerts` | [AlertOut](#alertout)[] | yes |  | Alerts |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "instrument": {
      "$ref": "#/components/schemas/InstrumentOut"
    },
    "documents": {
      "items": {
        "$ref": "#/components/schemas/DocumentOut"
      },
      "type": "array",
      "title": "Documents"
    },
    "fields": {
      "items": {
        "$ref": "#/components/schemas/FieldExtractOut"
      },
      "type": "array",
      "title": "Fields"
    },
    "checks": {
      "items": {
        "$ref": "#/components/schemas/CheckResultOut"
      },
      "type": "array",
      "title": "Checks"
    },
    "seal_checks": {
      "items": {
        "$ref": "#/components/schemas/SealCheckOut"
      },
      "type": "array",
      "title": "Seal Checks"
    },
    "letter_results": {
      "items": {
        "$ref": "#/components/schemas/LetterResultOut"
      },
      "type": "array",
      "title": "Letter Results"
    },
    "notes": {
      "items": {
        "$ref": "#/components/schemas/NoteOut"
      },
      "type": "array",
      "title": "Notes"
    },
    "decisions": {
      "items": {
        "$ref": "#/components/schemas/DecisionOut"
      },
      "type": "array",
      "title": "Decisions"
    },
    "confirmations": {
      "items": {
        "$ref": "#/components/schemas/ConfirmationOut"
      },
      "type": "array",
      "title": "Confirmations"
    },
    "alerts": {
      "items": {
        "$ref": "#/components/schemas/AlertOut"
      },
      "type": "array",
      "title": "Alerts"
    }
  },
  "type": "object",
  "required": [
    "instrument",
    "documents",
    "fields",
    "checks",
    "seal_checks",
    "letter_results",
    "notes",
    "decisions",
    "confirmations",
    "alerts"
  ],
  "title": "CaseOut"
}
```

</details>

### CheckResultOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `stage` | string | yes |  | Stage |
| `rule_id` | string | yes |  | Rule Id |
| `rule_version` | string | yes |  | Rule Version |
| `outcome` | string | yes |  | Outcome |
| `severity` | string | yes |  | Severity |
| `message` | string | yes |  | Message |
| `evidence_json` | object | yes |  | Evidence Json |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "stage": {
      "type": "string",
      "title": "Stage"
    },
    "rule_id": {
      "type": "string",
      "title": "Rule Id"
    },
    "rule_version": {
      "type": "string",
      "title": "Rule Version"
    },
    "outcome": {
      "type": "string",
      "title": "Outcome"
    },
    "severity": {
      "type": "string",
      "title": "Severity"
    },
    "message": {
      "type": "string",
      "title": "Message"
    },
    "evidence_json": {
      "additionalProperties": true,
      "type": "object",
      "title": "Evidence Json"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "stage",
    "rule_id",
    "rule_version",
    "outcome",
    "severity",
    "message",
    "evidence_json",
    "created_at"
  ],
  "title": "CheckResultOut"
}
```

</details>

### ClearanceIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `unit` | string | yes | minLength: `1`, maxLength: `64` | Unit |
| `outcome` | [ClearanceOutcome](#clearanceoutcome) | yes |  |  |
| `remarks` | string \| null | no |  | Remarks |
| `evidence_document_id` | integer \| null | no |  | Evidence Document Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "unit": {
      "type": "string",
      "maxLength": 64,
      "minLength": 1,
      "title": "Unit"
    },
    "outcome": {
      "$ref": "#/components/schemas/ClearanceOutcome"
    },
    "remarks": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 2000
        },
        {
          "type": "null"
        }
      ],
      "title": "Remarks"
    },
    "evidence_document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Evidence Document Id"
    }
  },
  "type": "object",
  "required": [
    "unit",
    "outcome"
  ],
  "title": "ClearanceIn"
}
```

</details>

### ClearanceOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `unit` | string | yes |  | Unit |
| `outcome` | string | yes |  | Outcome |
| `remarks` | string \| null | yes |  | Remarks |
| `evidence_document_id` | integer \| null | yes |  | Evidence Document Id |
| `signed_by` | integer | yes |  | Signed By |
| `signed_at` | string (date-time) | yes |  | Signed At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "unit": {
      "type": "string",
      "title": "Unit"
    },
    "outcome": {
      "type": "string",
      "title": "Outcome"
    },
    "remarks": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Remarks"
    },
    "evidence_document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Evidence Document Id"
    },
    "signed_by": {
      "type": "integer",
      "title": "Signed By"
    },
    "signed_at": {
      "type": "string",
      "format": "date-time",
      "title": "Signed At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "unit",
    "outcome",
    "remarks",
    "evidence_document_id",
    "signed_by",
    "signed_at"
  ],
  "title": "ClearanceOut"
}
```

</details>

### ClearanceOutcome

Enum: `cleared`, `objection`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "cleared",
    "objection"
  ],
  "title": "ClearanceOutcome"
}
```

</details>

### ConfirmationOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `instrument_id` | integer | yes |  | Instrument Id |
| `status` | string | yes |  | Status |
| `source` | string | yes |  | Source |
| `channel` | string \| null | yes |  | Channel |
| `request_ref` | string \| null | yes |  | Request Ref |
| `contact_id` | integer \| null | yes |  | Contact Id |
| `requested_at` | string (date-time) \| null | yes |  | Requested At |
| `reply_from` | string \| null | yes |  | Reply From |
| `reply_domain` | string \| null | yes |  | Reply Domain |
| `reply_date` | string (date) \| null | yes |  | Reply Date |
| `evidence_document_id` | integer \| null | yes |  | Evidence Document Id |
| `scope` | string \| null | yes |  | Scope |
| `as_of_date` | string (date) \| null | yes |  | As Of Date |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "source": {
      "type": "string",
      "title": "Source"
    },
    "channel": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Channel"
    },
    "request_ref": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Request Ref"
    },
    "contact_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Contact Id"
    },
    "requested_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Requested At"
    },
    "reply_from": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reply From"
    },
    "reply_domain": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reply Domain"
    },
    "reply_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reply Date"
    },
    "evidence_document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Evidence Document Id"
    },
    "scope": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Scope"
    },
    "as_of_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "As Of Date"
    }
  },
  "type": "object",
  "required": [
    "id",
    "instrument_id",
    "status",
    "source",
    "channel",
    "request_ref",
    "contact_id",
    "requested_at",
    "reply_from",
    "reply_domain",
    "reply_date",
    "evidence_document_id",
    "scope",
    "as_of_date"
  ],
  "title": "ConfirmationOut"
}
```

</details>

### ConfirmationReplyIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `confirmation_id` | integer | yes |  | Confirmation Id |
| `outcome` | `confirmed` \| `discrepancy` | yes |  | Outcome |
| `reply_from` | string | yes | maxLength: `320`, pattern: `^[^@\s]+@[^@\s]+$` | Reply From |
| `channel` | `email` \| `letter` \| `portal` | yes |  | Channel |
| `reply_date` | string (date) | yes |  | Reply Date |
| `as_of_date` | string (date) | yes |  | As Of Date |
| `scope` | string | yes | minLength: `3`, maxLength: `2000` | Scope |
| `evidence_document_id` | integer \| null | no |  | Evidence Document Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "confirmation_id": {
      "type": "integer",
      "title": "Confirmation Id"
    },
    "outcome": {
      "type": "string",
      "enum": [
        "confirmed",
        "discrepancy"
      ],
      "title": "Outcome"
    },
    "reply_from": {
      "type": "string",
      "maxLength": 320,
      "pattern": "^[^@\\s]+@[^@\\s]+$",
      "title": "Reply From"
    },
    "channel": {
      "type": "string",
      "enum": [
        "email",
        "letter",
        "portal"
      ],
      "title": "Channel"
    },
    "reply_date": {
      "type": "string",
      "format": "date",
      "title": "Reply Date"
    },
    "as_of_date": {
      "type": "string",
      "format": "date",
      "title": "As Of Date"
    },
    "scope": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Scope"
    },
    "evidence_document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Evidence Document Id"
    }
  },
  "type": "object",
  "required": [
    "confirmation_id",
    "outcome",
    "reply_from",
    "channel",
    "reply_date",
    "as_of_date",
    "scope"
  ],
  "title": "ConfirmationReplyIn"
}
```

</details>

### ConfirmationRequestIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `contact_id` | integer \| null | no |  | Contact Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "contact_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Contact Id"
    }
  },
  "type": "object",
  "title": "ConfirmationRequestIn"
}
```

</details>

### ConfirmationStatus

Enum: `unconfirmed`, `seal_valid`, `confirmed_simulator`, `confirmed_manual`, `discrepancy`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "unconfirmed",
    "seal_valid",
    "confirmed_simulator",
    "confirmed_manual",
    "discrepancy"
  ],
  "title": "ConfirmationStatus"
}
```

</details>

### CorrectionIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `document_id` | integer | yes |  | Document Id |
| `value` | string | yes | minLength: `1`, maxLength: `500` | Value |
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "document_id": {
      "type": "integer",
      "title": "Document Id"
    },
    "value": {
      "type": "string",
      "maxLength": 500,
      "minLength": 1,
      "title": "Value"
    },
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "document_id",
    "value",
    "reason"
  ],
  "title": "CorrectionIn"
}
```

</details>

### Decision

Enum: `accept`, `return`, `hold`, `refer`, `reject`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "accept",
    "return",
    "hold",
    "refer",
    "reject"
  ],
  "title": "Decision"
}
```

</details>

### DecisionIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `decision` | [Decision](#decision) | yes |  |  |
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "decision": {
      "$ref": "#/components/schemas/Decision"
    },
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "decision",
    "reason"
  ],
  "title": "DecisionIn"
}
```

</details>

### DecisionOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `instrument_id` | integer | yes |  | Instrument Id |
| `decision` | string | yes |  | Decision |
| `reason` | string | yes |  | Reason |
| `priority` | string \| null | yes |  | Priority |
| `state` | string | yes |  | State |
| `decided_by` | integer | yes |  | Decided By |
| `decided_at` | string (date-time) | yes |  | Decided At |
| `approved_by` | integer \| null | yes |  | Approved By |
| `approved_at` | string (date-time) \| null | yes |  | Approved At |
| `approver_reason` | string \| null | yes |  | Approver Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "decision": {
      "type": "string",
      "title": "Decision"
    },
    "reason": {
      "type": "string",
      "title": "Reason"
    },
    "priority": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Priority"
    },
    "state": {
      "type": "string",
      "title": "State"
    },
    "decided_by": {
      "type": "integer",
      "title": "Decided By"
    },
    "decided_at": {
      "type": "string",
      "format": "date-time",
      "title": "Decided At"
    },
    "approved_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Approved By"
    },
    "approved_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Approved At"
    },
    "approver_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Approver Reason"
    }
  },
  "type": "object",
  "required": [
    "id",
    "instrument_id",
    "decision",
    "reason",
    "priority",
    "state",
    "decided_by",
    "decided_at",
    "approved_by",
    "approved_at",
    "approver_reason"
  ],
  "title": "DecisionOut"
}
```

</details>

### DecisionStatus

Enum: `undecided`, `accepted`, `returned`, `rejected`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "undecided",
    "accepted",
    "returned",
    "rejected"
  ],
  "title": "DecisionStatus"
}
```

</details>

### DocKind

Enum: `payment_receipt`, `fdr_advice`, `affidavit_3`, `affidavit_6`, `loa_eoa`, `bank_letter`, `request_letter`, `other`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "payment_receipt",
    "fdr_advice",
    "affidavit_3",
    "affidavit_6",
    "loa_eoa",
    "bank_letter",
    "request_letter",
    "other"
  ],
  "title": "DocKind"
}
```

</details>

### DocumentOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `owner_type` | string | yes |  | Owner Type |
| `owner_id` | integer | yes |  | Owner Id |
| `kind` | string | yes |  | Kind |
| `detected_kind` | string \| null | yes |  | Detected Kind |
| `kind_score` | number \| null | yes |  | Kind Score |
| `filename` | string | yes |  | Filename |
| `content_type` | string | yes |  | Content Type |
| `size` | integer | yes |  | Size |
| `sha256` | string | yes |  | Sha256 |
| `pages` | integer | yes |  | Pages |
| `version` | integer | yes |  | Version |
| `processing_status` | string | yes |  | Processing Status |
| `error` | string \| null | yes |  | Error |
| `qr_token` | string \| null | yes |  | Qr Token |
| `pdf_meta` | object \| null | yes |  | Pdf Meta |
| `uploaded_by` | integer | yes |  | Uploaded By |
| `uploaded_at` | string (date-time) | yes |  | Uploaded At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "owner_type": {
      "type": "string",
      "title": "Owner Type"
    },
    "owner_id": {
      "type": "integer",
      "title": "Owner Id"
    },
    "kind": {
      "type": "string",
      "title": "Kind"
    },
    "detected_kind": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Detected Kind"
    },
    "kind_score": {
      "anyOf": [
        {
          "type": "number"
        },
        {
          "type": "null"
        }
      ],
      "title": "Kind Score"
    },
    "filename": {
      "type": "string",
      "title": "Filename"
    },
    "content_type": {
      "type": "string",
      "title": "Content Type"
    },
    "size": {
      "type": "integer",
      "title": "Size"
    },
    "sha256": {
      "type": "string",
      "title": "Sha256"
    },
    "pages": {
      "type": "integer",
      "title": "Pages"
    },
    "version": {
      "type": "integer",
      "title": "Version"
    },
    "processing_status": {
      "type": "string",
      "title": "Processing Status"
    },
    "error": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Error"
    },
    "qr_token": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Qr Token"
    },
    "pdf_meta": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "title": "Pdf Meta"
    },
    "uploaded_by": {
      "type": "integer",
      "title": "Uploaded By"
    },
    "uploaded_at": {
      "type": "string",
      "format": "date-time",
      "title": "Uploaded At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "owner_type",
    "owner_id",
    "kind",
    "detected_kind",
    "kind_score",
    "filename",
    "content_type",
    "size",
    "sha256",
    "pages",
    "version",
    "processing_status",
    "error",
    "qr_token",
    "pdf_meta",
    "uploaded_by",
    "uploaded_at"
  ],
  "title": "DocumentOut"
}
```

</details>

### FieldExtractOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `document_id` | integer | yes |  | Document Id |
| `field_name` | string | yes |  | Field Name |
| `raw_text` | string \| null | yes |  | Raw Text |
| `normalised` | string \| null | yes |  | Normalised |
| `page` | integer \| null | yes |  | Page |
| `box` | number[] \| null | yes |  | Box |
| `confidence` | number | yes |  | Confidence |
| `method` | string | yes |  | Method |
| `review_status` | string | yes |  | Review Status |
| `corrected_value` | string \| null | yes |  | Corrected Value |
| `corrected_by` | integer \| null | yes |  | Corrected By |
| `corrected_reason` | string \| null | yes |  | Corrected Reason |
| `corrected_at` | string (date-time) \| null | yes |  | Corrected At |
| `value` | string \| null | yes |  | Value |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "document_id": {
      "type": "integer",
      "title": "Document Id"
    },
    "field_name": {
      "type": "string",
      "title": "Field Name"
    },
    "raw_text": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Raw Text"
    },
    "normalised": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Normalised"
    },
    "page": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Page"
    },
    "box": {
      "anyOf": [
        {
          "items": {
            "type": "number"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "title": "Box"
    },
    "confidence": {
      "type": "number",
      "title": "Confidence"
    },
    "method": {
      "type": "string",
      "title": "Method"
    },
    "review_status": {
      "type": "string",
      "title": "Review Status"
    },
    "corrected_value": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Corrected Value"
    },
    "corrected_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Corrected By"
    },
    "corrected_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Corrected Reason"
    },
    "corrected_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Corrected At"
    },
    "value": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Value"
    }
  },
  "type": "object",
  "required": [
    "id",
    "document_id",
    "field_name",
    "raw_text",
    "normalised",
    "page",
    "box",
    "confidence",
    "method",
    "review_status",
    "corrected_value",
    "corrected_by",
    "corrected_reason",
    "corrected_at",
    "value"
  ],
  "title": "FieldExtractOut"
}
```

</details>

### HTTPValidationError

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `detail` | [ValidationError](#validationerror)[] | no |  | Detail |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "detail": {
      "items": {
        "$ref": "#/components/schemas/ValidationError"
      },
      "type": "array",
      "title": "Detail"
    }
  },
  "type": "object",
  "title": "HTTPValidationError"
}
```

</details>

### InstitutionIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `permanent_id` | string | yes | minLength: `1`, maxLength: `64` | Permanent Id |
| `name` | string | yes | minLength: `1`, maxLength: `300` | Name |
| `trust_name` | string \| null | no |  | Trust Name |
| `address` | string \| null | no |  | Address |
| `ownership` | [Ownership](#ownership) | no | default: `private` |  |
| `region_category` | `north_east` \| `jammu_kashmir` \| `ladakh` \| `aspirational_district` \| `andaman_nicobar` \| `lakshadweep` \| null | no |  | Region Category |
| `women_only` | boolean | no | default: `False` | Women Only |
| `pwd_only` | boolean | no | default: `False` | Pwd Only |
| `inception_date` | string (date) \| null | no |  | Inception Date |
| `land_status` | [LandStatus](#landstatus) | no | default: `owned` |  |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "permanent_id": {
      "type": "string",
      "maxLength": 64,
      "minLength": 1,
      "title": "Permanent Id"
    },
    "name": {
      "type": "string",
      "maxLength": 300,
      "minLength": 1,
      "title": "Name"
    },
    "trust_name": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 300
        },
        {
          "type": "null"
        }
      ],
      "title": "Trust Name"
    },
    "address": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 2000
        },
        {
          "type": "null"
        }
      ],
      "title": "Address"
    },
    "ownership": {
      "$ref": "#/components/schemas/Ownership",
      "default": "private"
    },
    "region_category": {
      "anyOf": [
        {
          "type": "string",
          "enum": [
            "north_east",
            "jammu_kashmir",
            "ladakh",
            "aspirational_district",
            "andaman_nicobar",
            "lakshadweep"
          ]
        },
        {
          "type": "null"
        }
      ],
      "title": "Region Category"
    },
    "women_only": {
      "type": "boolean",
      "title": "Women Only",
      "default": false
    },
    "pwd_only": {
      "type": "boolean",
      "title": "Pwd Only",
      "default": false
    },
    "inception_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Inception Date"
    },
    "land_status": {
      "$ref": "#/components/schemas/LandStatus",
      "default": "owned"
    }
  },
  "type": "object",
  "required": [
    "permanent_id",
    "name"
  ],
  "title": "InstitutionIn"
}
```

</details>

### InstitutionOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `permanent_id` | string | yes |  | Permanent Id |
| `name` | string | yes |  | Name |
| `trust_name` | string \| null | yes |  | Trust Name |
| `address` | string \| null | yes |  | Address |
| `ownership` | string | yes |  | Ownership |
| `region_category` | string \| null | yes |  | Region Category |
| `women_only` | boolean | yes |  | Women Only |
| `pwd_only` | boolean | yes |  | Pwd Only |
| `inception_date` | string (date) \| null | yes |  | Inception Date |
| `land_status` | string | yes |  | Land Status |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "permanent_id": {
      "type": "string",
      "title": "Permanent Id"
    },
    "name": {
      "type": "string",
      "title": "Name"
    },
    "trust_name": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Trust Name"
    },
    "address": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Address"
    },
    "ownership": {
      "type": "string",
      "title": "Ownership"
    },
    "region_category": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Region Category"
    },
    "women_only": {
      "type": "boolean",
      "title": "Women Only"
    },
    "pwd_only": {
      "type": "boolean",
      "title": "Pwd Only"
    },
    "inception_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Inception Date"
    },
    "land_status": {
      "type": "string",
      "title": "Land Status"
    }
  },
  "type": "object",
  "required": [
    "id",
    "permanent_id",
    "name",
    "trust_name",
    "address",
    "ownership",
    "region_category",
    "women_only",
    "pwd_only",
    "inception_date",
    "land_status"
  ],
  "title": "InstitutionOut"
}
```

</details>

### InstrumentIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `institution_id` | integer \| null | no |  | Institution Id |
| `application_id` | integer \| null | no |  | Application Id |
| `route` | [Route](#route) | yes |  |  |
| `type` | string \| null | no |  | Type |
| `bank` | string \| null | no |  | Bank |
| `branch` | string \| null | no |  | Branch |
| `ifsc` | string \| null | no |  | Ifsc |
| `number` | string \| null | no |  | Number |
| `holders` | string[] | no |  | Holders |
| `principal` | integer | yes | minimum: `0.0` | paise |
| `issue_date` | string (date) \| null | no |  | Issue Date |
| `maturity_date` | string (date) \| null | no |  | Maturity Date |
| `rate` | string \| null | no |  | Rate |
| `maturity_value` | integer \| null | no |  | paise |
| `payout` | string \| null | no |  | Payout |
| `lien_beneficiary` | string \| null | no |  | Lien Beneficiary |
| `lien_amount` | integer \| null | no |  | paise |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    },
    "application_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Application Id"
    },
    "route": {
      "$ref": "#/components/schemas/Route"
    },
    "type": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 32
        },
        {
          "type": "null"
        }
      ],
      "title": "Type"
    },
    "bank": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Bank"
    },
    "branch": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Branch"
    },
    "ifsc": {
      "anyOf": [
        {
          "type": "string",
          "pattern": "^[A-Z]{4}0[A-Z0-9]{6}$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ifsc"
    },
    "number": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 64
        },
        {
          "type": "null"
        }
      ],
      "title": "Number"
    },
    "holders": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 10,
      "title": "Holders"
    },
    "principal": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Principal",
      "description": "paise"
    },
    "issue_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Issue Date"
    },
    "maturity_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Date"
    },
    "rate": {
      "anyOf": [
        {
          "type": "string",
          "pattern": "^\\d{1,2}\\.\\d{2}$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Rate"
    },
    "maturity_value": {
      "anyOf": [
        {
          "type": "integer",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Value",
      "description": "paise"
    },
    "payout": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 32
        },
        {
          "type": "null"
        }
      ],
      "title": "Payout"
    },
    "lien_beneficiary": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Beneficiary"
    },
    "lien_amount": {
      "anyOf": [
        {
          "type": "integer",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Amount",
      "description": "paise"
    }
  },
  "type": "object",
  "required": [
    "route",
    "principal"
  ],
  "title": "InstrumentIn"
}
```

</details>

### InstrumentOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `institution_id` | integer | yes |  | Institution Id |
| `application_id` | integer \| null | yes |  | Application Id |
| `route` | string | yes |  | Route |
| `type` | string \| null | yes |  | Type |
| `bank` | string \| null | yes |  | Bank |
| `branch` | string \| null | yes |  | Branch |
| `ifsc` | string \| null | yes |  | Ifsc |
| `number` | string \| null | yes |  | Number |
| `holders` | string[] | yes |  | Holders |
| `principal` | integer | yes |  | Principal |
| `issue_date` | string (date) \| null | yes |  | Issue Date |
| `maturity_date` | string (date) \| null | yes |  | Maturity Date |
| `rate` | string \| null | yes |  | Rate |
| `maturity_value` | integer \| null | yes |  | Maturity Value |
| `payout` | string \| null | yes |  | Payout |
| `lien_beneficiary` | string \| null | yes |  | Lien Beneficiary |
| `lien_amount` | integer \| null | yes |  | Lien Amount |
| `processing_status` | string | yes |  | Processing Status |
| `screening_status` | string | yes |  | Screening Status |
| `confirmation_status` | string | yes |  | Confirmation Status |
| `decision_status` | string | yes |  | Decision Status |
| `lifecycle_status` | string \| null | yes |  | Lifecycle Status |
| `review_priority` | string \| null | yes |  | Review Priority |
| `priority_reasons` | object[] | yes |  | Priority Reasons |
| `review_wait` | string \| null | yes |  | Review Wait |
| `parent_instrument_id` | integer \| null | yes |  | Parent Instrument Id |
| `renewal_reason` | string \| null | yes |  | Renewal Reason |
| `simbank_fd_number` | string \| null | yes |  | Simbank Fd Number |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "institution_id": {
      "type": "integer",
      "title": "Institution Id"
    },
    "application_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Application Id"
    },
    "route": {
      "type": "string",
      "title": "Route"
    },
    "type": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Type"
    },
    "bank": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Bank"
    },
    "branch": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Branch"
    },
    "ifsc": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ifsc"
    },
    "number": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Number"
    },
    "holders": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Holders"
    },
    "principal": {
      "type": "integer",
      "title": "Principal"
    },
    "issue_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Issue Date"
    },
    "maturity_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Date"
    },
    "rate": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Rate"
    },
    "maturity_value": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Value"
    },
    "payout": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Payout"
    },
    "lien_beneficiary": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Beneficiary"
    },
    "lien_amount": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Amount"
    },
    "processing_status": {
      "type": "string",
      "title": "Processing Status"
    },
    "screening_status": {
      "type": "string",
      "title": "Screening Status"
    },
    "confirmation_status": {
      "type": "string",
      "title": "Confirmation Status"
    },
    "decision_status": {
      "type": "string",
      "title": "Decision Status"
    },
    "lifecycle_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Lifecycle Status"
    },
    "review_priority": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Review Priority"
    },
    "priority_reasons": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Priority Reasons"
    },
    "review_wait": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Review Wait"
    },
    "parent_instrument_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Parent Instrument Id"
    },
    "renewal_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Renewal Reason"
    },
    "simbank_fd_number": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Simbank Fd Number"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "institution_id",
    "application_id",
    "route",
    "type",
    "bank",
    "branch",
    "ifsc",
    "number",
    "holders",
    "principal",
    "issue_date",
    "maturity_date",
    "rate",
    "maturity_value",
    "payout",
    "lien_beneficiary",
    "lien_amount",
    "processing_status",
    "screening_status",
    "confirmation_status",
    "decision_status",
    "lifecycle_status",
    "review_priority",
    "priority_reasons",
    "review_wait",
    "parent_instrument_id",
    "renewal_reason",
    "simbank_fd_number",
    "created_at"
  ],
  "title": "InstrumentOut"
}
```

</details>

### JobsQueuedOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `job_ids` | integer[] | yes |  | Job Ids |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "job_ids": {
      "items": {
        "type": "integer"
      },
      "type": "array",
      "title": "Job Ids"
    }
  },
  "type": "object",
  "required": [
    "job_ids"
  ],
  "title": "JobsQueuedOut"
}
```

</details>

### LabResultsOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `run` | [LabRunOut](#labrunout) | yes |  |  |
| `passed` | integer | yes |  | Passed |
| `total` | integer | yes |  | Total |
| `notice` | string | yes |  | Notice |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "run": {
      "$ref": "#/components/schemas/LabRunOut"
    },
    "passed": {
      "type": "integer",
      "title": "Passed"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "notice": {
      "type": "string",
      "title": "Notice"
    }
  },
  "type": "object",
  "required": [
    "run",
    "passed",
    "total",
    "notice"
  ],
  "title": "LabResultsOut"
}
```

</details>

### LabRunOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `status` | string | yes |  | Status |
| `started_by` | integer | yes |  | Started By |
| `created_at` | string (date-time) | yes |  | Created At |
| `finished_at` | string (date-time) \| null | yes |  | Finished At |
| `error` | string \| null | yes |  | Error |
| `suites_json` | object[] | yes |  | Suites Json |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "started_by": {
      "type": "integer",
      "title": "Started By"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    },
    "finished_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Finished At"
    },
    "error": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Error"
    },
    "suites_json": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Suites Json"
    }
  },
  "type": "object",
  "required": [
    "id",
    "status",
    "started_by",
    "created_at",
    "finished_at",
    "error",
    "suites_json"
  ],
  "title": "LabRunOut"
}
```

</details>

### LandStatus

Enum: `owned`, `leased_private`, `leased_government`, `mixed`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "owned",
    "leased_private",
    "leased_government",
    "mixed"
  ],
  "title": "LandStatus"
}
```

</details>

### LetterResultOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `document_id` | integer | yes |  | Document Id |
| `clause_id` | string | yes |  | Clause Id |
| `state` | string | yes |  | State |
| `quoted_text` | string \| null | yes |  | Quoted Text |
| `page` | integer \| null | yes |  | Page |
| `rule_hit` | string \| null | yes |  | Rule Hit |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "document_id": {
      "type": "integer",
      "title": "Document Id"
    },
    "clause_id": {
      "type": "string",
      "title": "Clause Id"
    },
    "state": {
      "type": "string",
      "title": "State"
    },
    "quoted_text": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Quoted Text"
    },
    "page": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Page"
    },
    "rule_hit": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Rule Hit"
    }
  },
  "type": "object",
  "required": [
    "id",
    "document_id",
    "clause_id",
    "state",
    "quoted_text",
    "page",
    "rule_hit"
  ],
  "title": "LetterResultOut"
}
```

</details>

### LifecycleStatus

Enum: `active`, `expiring`, `matured`, `renewed`, `release_requested`, `cleared`, `released`, `closed`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "active",
    "expiring",
    "matured",
    "renewed",
    "release_requested",
    "cleared",
    "released",
    "closed"
  ],
  "title": "LifecycleStatus"
}
```

</details>

### LoginIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `email` | string | yes | minLength: `3`, maxLength: `320` | Email |
| `password` | string | yes | minLength: `1`, maxLength: `256` | Password |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "email": {
      "type": "string",
      "maxLength": 320,
      "minLength": 3,
      "title": "Email"
    },
    "password": {
      "type": "string",
      "maxLength": 256,
      "minLength": 1,
      "title": "Password"
    }
  },
  "type": "object",
  "required": [
    "email",
    "password"
  ],
  "title": "LoginIn"
}
```

</details>

### NoteIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `kind` | `note` \| `recommendation` | no | default: `note` | Kind |
| `body` | string | yes | minLength: `1`, maxLength: `5000` | Body |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "kind": {
      "type": "string",
      "enum": [
        "note",
        "recommendation"
      ],
      "title": "Kind",
      "default": "note"
    },
    "body": {
      "type": "string",
      "maxLength": 5000,
      "minLength": 1,
      "title": "Body"
    }
  },
  "type": "object",
  "required": [
    "body"
  ],
  "title": "NoteIn"
}
```

</details>

### NoteOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `instrument_id` | integer | yes |  | Instrument Id |
| `author_id` | integer | yes |  | Author Id |
| `kind` | string | yes |  | Kind |
| `body` | string | yes |  | Body |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "author_id": {
      "type": "integer",
      "title": "Author Id"
    },
    "kind": {
      "type": "string",
      "title": "Kind"
    },
    "body": {
      "type": "string",
      "title": "Body"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "instrument_id",
    "author_id",
    "kind",
    "body",
    "created_at"
  ],
  "title": "NoteOut"
}
```

</details>

### OrderIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `type` | `noc` \| `sanction` | yes |  | Type |
| `reference` | string | yes | minLength: `1`, maxLength: `128` | Reference |
| `date` | string (date) | yes |  | Date |
| `document_id` | integer \| null | no |  | Document Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "type": {
      "type": "string",
      "enum": [
        "noc",
        "sanction"
      ],
      "title": "Type"
    },
    "reference": {
      "type": "string",
      "maxLength": 128,
      "minLength": 1,
      "title": "Reference"
    },
    "date": {
      "type": "string",
      "format": "date",
      "title": "Date"
    },
    "document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Document Id"
    }
  },
  "type": "object",
  "required": [
    "type",
    "reference",
    "date"
  ],
  "title": "OrderIn"
}
```

</details>

### OrderOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `type` | string | yes |  | Type |
| `reference` | string | yes |  | Reference |
| `date` | string (date) | yes |  | Date |
| `document_id` | integer \| null | yes |  | Document Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "type": {
      "type": "string",
      "title": "Type"
    },
    "reference": {
      "type": "string",
      "title": "Reference"
    },
    "date": {
      "type": "string",
      "format": "date",
      "title": "Date"
    },
    "document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Document Id"
    }
  },
  "type": "object",
  "required": [
    "id",
    "type",
    "reference",
    "date",
    "document_id"
  ],
  "title": "OrderOut"
}
```

</details>

### OwnerType

Enum: `instrument`, `application`, `release_case`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "instrument",
    "application",
    "release_case"
  ],
  "title": "OwnerType"
}
```

</details>

### Ownership

Enum: `private`, `government`, `government_aided`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "private",
    "government",
    "government_aided"
  ],
  "title": "Ownership"
}
```

</details>

### Page_AlertOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [AlertOut](#alertout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/AlertOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[AlertOut]"
}
```

</details>

### Page_ApplicationOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [ApplicationOut](#applicationout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/ApplicationOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[ApplicationOut]"
}
```

</details>

### Page_AuditOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [AuditOut](#auditout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/AuditOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[AuditOut]"
}
```

</details>

### Page_InstitutionOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [InstitutionOut](#institutionout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/InstitutionOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[InstitutionOut]"
}
```

</details>

### Page_InstrumentOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [InstrumentOut](#instrumentout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/InstrumentOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[InstrumentOut]"
}
```

</details>

### Page_ReleaseOut_

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `items` | [ReleaseOut](#releaseout)[] | yes |  | Items |
| `total` | integer | yes |  | Total |
| `limit` | integer | yes |  | Limit |
| `offset` | integer | yes |  | Offset |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "items": {
      "items": {
        "$ref": "#/components/schemas/ReleaseOut"
      },
      "type": "array",
      "title": "Items"
    },
    "total": {
      "type": "integer",
      "title": "Total"
    },
    "limit": {
      "type": "integer",
      "title": "Limit"
    },
    "offset": {
      "type": "integer",
      "title": "Offset"
    }
  },
  "type": "object",
  "required": [
    "items",
    "total",
    "limit",
    "offset"
  ],
  "title": "Page[ReleaseOut]"
}
```

</details>

### ProcessingStatus

Enum: `uploaded`, `extracting`, `needs_correction`, `ready_for_review`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "uploaded",
    "extracting",
    "needs_correction",
    "ready_for_review"
  ],
  "title": "ProcessingStatus"
}
```

</details>

### Programme

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `discipline` | `engineering` \| `planning` \| `applied_arts` \| `design` \| `hmct` \| `computer_applications` \| `management` | yes |  | Discipline |
| `level` | `diploma` \| `ug` \| `pg` | yes |  | Level |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "discipline": {
      "type": "string",
      "enum": [
        "engineering",
        "planning",
        "applied_arts",
        "design",
        "hmct",
        "computer_applications",
        "management"
      ],
      "title": "Discipline"
    },
    "level": {
      "type": "string",
      "enum": [
        "diploma",
        "ug",
        "pg"
      ],
      "title": "Level"
    }
  },
  "type": "object",
  "required": [
    "discipline",
    "level"
  ],
  "title": "Programme"
}
```

</details>

### ReasonIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "reason"
  ],
  "title": "ReasonIn"
}
```

</details>

### ReleaseDetailOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `case` | [ReleaseOut](#releaseout) | yes |  |  |
| `instrument` | [InstrumentOut](#instrumentout) | yes |  |  |
| `clearances` | [ClearanceOut](#clearanceout)[] | yes |  | Clearances |
| `orders` | [OrderOut](#orderout)[] | yes |  | Orders |
| `documents` | [DocumentOut](#documentout)[] | yes |  | Documents |
| `required_units` | string[] | yes |  | Required Units |
| `order_type` | string | yes |  | Order Type |
| `instruction` | object \| null | yes |  | Instruction |
| `ack` | object \| null | yes |  | Ack |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "case": {
      "$ref": "#/components/schemas/ReleaseOut"
    },
    "instrument": {
      "$ref": "#/components/schemas/InstrumentOut"
    },
    "clearances": {
      "items": {
        "$ref": "#/components/schemas/ClearanceOut"
      },
      "type": "array",
      "title": "Clearances"
    },
    "orders": {
      "items": {
        "$ref": "#/components/schemas/OrderOut"
      },
      "type": "array",
      "title": "Orders"
    },
    "documents": {
      "items": {
        "$ref": "#/components/schemas/DocumentOut"
      },
      "type": "array",
      "title": "Documents"
    },
    "required_units": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "title": "Required Units"
    },
    "order_type": {
      "type": "string",
      "title": "Order Type"
    },
    "instruction": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "title": "Instruction"
    },
    "ack": {
      "anyOf": [
        {
          "additionalProperties": true,
          "type": "object"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ack"
    }
  },
  "type": "object",
  "required": [
    "case",
    "instrument",
    "clearances",
    "orders",
    "documents",
    "required_units",
    "order_type",
    "instruction",
    "ack"
  ],
  "title": "ReleaseDetailOut"
}
```

</details>

### ReleaseIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `instrument_id` | integer | yes |  | Instrument Id |
| `reason` | string \| null | no |  | Reason |
| `embezzlement_matter` | boolean | yes |  | Embezzlement Matter |
| `declarations` | map&lt;string, boolean&gt; | no |  | Declarations |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 2000
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason"
    },
    "embezzlement_matter": {
      "type": "boolean",
      "title": "Embezzlement Matter"
    },
    "declarations": {
      "additionalProperties": {
        "type": "boolean"
      },
      "type": "object",
      "maxProperties": 20,
      "title": "Declarations"
    }
  },
  "type": "object",
  "required": [
    "instrument_id",
    "embezzlement_matter"
  ],
  "title": "ReleaseIn"
}
```

</details>

### ReleaseOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `instrument_id` | integer | yes |  | Instrument Id |
| `status` | string | yes |  | Status |
| `reason` | string \| null | yes |  | Reason |
| `embezzlement_matter` | boolean | yes |  | Embezzlement Matter |
| `declarations` | map&lt;string, boolean&gt; | yes |  | Declarations |
| `precheck_json` | object[] | yes |  | Precheck Json |
| `penalty_amount` | integer \| null | yes |  | Penalty Amount |
| `balance_amount` | integer \| null | yes |  | Balance Amount |
| `requested_by` | integer \| null | yes |  | Requested By |
| `prepared_by` | integer \| null | yes |  | Prepared By |
| `approved_by` | integer \| null | yes |  | Approved By |
| `approved_at` | string (date-time) \| null | yes |  | Approved At |
| `clearance_hash` | string \| null | yes |  | Clearance Hash |
| `instruction_id` | string \| null | yes |  | Instruction Id |
| `ack_status` | string \| null | yes |  | Ack Status |
| `refusal_reason` | string \| null | yes |  | Refusal Reason |
| `closed_at` | string (date-time) \| null | yes |  | Closed At |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "instrument_id": {
      "type": "integer",
      "title": "Instrument Id"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason"
    },
    "embezzlement_matter": {
      "type": "boolean",
      "title": "Embezzlement Matter"
    },
    "declarations": {
      "additionalProperties": {
        "type": "boolean"
      },
      "type": "object",
      "title": "Declarations"
    },
    "precheck_json": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Precheck Json"
    },
    "penalty_amount": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Penalty Amount"
    },
    "balance_amount": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Balance Amount"
    },
    "requested_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Requested By"
    },
    "prepared_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Prepared By"
    },
    "approved_by": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Approved By"
    },
    "approved_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Approved At"
    },
    "clearance_hash": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Clearance Hash"
    },
    "instruction_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Instruction Id"
    },
    "ack_status": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ack Status"
    },
    "refusal_reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Refusal Reason"
    },
    "closed_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Closed At"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "instrument_id",
    "status",
    "reason",
    "embezzlement_matter",
    "declarations",
    "precheck_json",
    "penalty_amount",
    "balance_amount",
    "requested_by",
    "prepared_by",
    "approved_by",
    "approved_at",
    "clearance_hash",
    "instruction_id",
    "ack_status",
    "refusal_reason",
    "closed_at",
    "created_at"
  ],
  "title": "ReleaseOut"
}
```

</details>

### ReleaseStatus

Enum: `requested`, `blocked`, `awaiting_clearances`, `awaiting_order`, `awaiting_approval`, `approved`, `sending`, `refused`, `closed`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "requested",
    "blocked",
    "awaiting_clearances",
    "awaiting_order",
    "awaiting_approval",
    "approved",
    "sending",
    "refused",
    "closed"
  ],
  "title": "ReleaseStatus"
}
```

</details>

### RenewalIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `institution_id` | integer \| null | no |  | Institution Id |
| `application_id` | integer \| null | no |  | Application Id |
| `route` | [Route](#route) | yes |  |  |
| `type` | string \| null | no |  | Type |
| `bank` | string \| null | no |  | Bank |
| `branch` | string \| null | no |  | Branch |
| `ifsc` | string \| null | no |  | Ifsc |
| `number` | string \| null | no |  | Number |
| `holders` | string[] | no |  | Holders |
| `principal` | integer | yes | minimum: `0.0` | paise |
| `issue_date` | string (date) \| null | no |  | Issue Date |
| `maturity_date` | string (date) \| null | no |  | Maturity Date |
| `rate` | string \| null | no |  | Rate |
| `maturity_value` | integer \| null | no |  | paise |
| `payout` | string \| null | no |  | Payout |
| `lien_beneficiary` | string \| null | no |  | Lien Beneficiary |
| `lien_amount` | integer \| null | no |  | paise |
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    },
    "application_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Application Id"
    },
    "route": {
      "$ref": "#/components/schemas/Route"
    },
    "type": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 32
        },
        {
          "type": "null"
        }
      ],
      "title": "Type"
    },
    "bank": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Bank"
    },
    "branch": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Branch"
    },
    "ifsc": {
      "anyOf": [
        {
          "type": "string",
          "pattern": "^[A-Z]{4}0[A-Z0-9]{6}$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Ifsc"
    },
    "number": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 64
        },
        {
          "type": "null"
        }
      ],
      "title": "Number"
    },
    "holders": {
      "items": {
        "type": "string"
      },
      "type": "array",
      "maxItems": 10,
      "title": "Holders"
    },
    "principal": {
      "type": "integer",
      "minimum": 0.0,
      "title": "Principal",
      "description": "paise"
    },
    "issue_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Issue Date"
    },
    "maturity_date": {
      "anyOf": [
        {
          "type": "string",
          "format": "date"
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Date"
    },
    "rate": {
      "anyOf": [
        {
          "type": "string",
          "pattern": "^\\d{1,2}\\.\\d{2}$"
        },
        {
          "type": "null"
        }
      ],
      "title": "Rate"
    },
    "maturity_value": {
      "anyOf": [
        {
          "type": "integer",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Maturity Value",
      "description": "paise"
    },
    "payout": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 32
        },
        {
          "type": "null"
        }
      ],
      "title": "Payout"
    },
    "lien_beneficiary": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 200
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Beneficiary"
    },
    "lien_amount": {
      "anyOf": [
        {
          "type": "integer",
          "minimum": 0.0
        },
        {
          "type": "null"
        }
      ],
      "title": "Lien Amount",
      "description": "paise"
    },
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "route",
    "principal",
    "reason"
  ],
  "title": "RenewalIn"
}
```

</details>

### ReplayOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `status` | string | yes |  | Status |
| `reason` | string \| null | no |  | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "status": {
      "type": "string",
      "title": "Status"
    },
    "reason": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "status"
  ],
  "title": "ReplayOut"
}
```

</details>

### Role

Enum: `institution`, `scrutiny`, `approver`, `clearance`, `approval_bureau`, `council`, `admin`, `auditor`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "institution",
    "scrutiny",
    "approver",
    "clearance",
    "approval_bureau",
    "council",
    "admin",
    "auditor"
  ],
  "title": "Role"
}
```

</details>

### Route

Enum: `online_payment`, `legacy_fdr`, `rpgf`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "online_payment",
    "legacy_fdr",
    "rpgf"
  ],
  "title": "Route"
}
```

</details>

### RuleOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | string | yes |  | Id |
| `name` | string | yes |  | Name |
| `version` | integer | yes |  | Version |
| `edition` | string | yes |  | Edition |
| `amendment` | string \| null | yes |  | Amendment |
| `clause` | string | yes |  | Clause |
| `page` | integer \| null | yes |  | Page |
| `status` | string | yes |  | Status |
| `params` | object | yes |  | Params |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "string",
      "title": "Id"
    },
    "name": {
      "type": "string",
      "title": "Name"
    },
    "version": {
      "type": "integer",
      "title": "Version"
    },
    "edition": {
      "type": "string",
      "title": "Edition"
    },
    "amendment": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Amendment"
    },
    "clause": {
      "type": "string",
      "title": "Clause"
    },
    "page": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Page"
    },
    "status": {
      "type": "string",
      "title": "Status"
    },
    "params": {
      "additionalProperties": true,
      "type": "object",
      "title": "Params"
    }
  },
  "type": "object",
  "required": [
    "id",
    "name",
    "version",
    "edition",
    "amendment",
    "clause",
    "page",
    "status",
    "params"
  ],
  "title": "RuleOut"
}
```

</details>

### RuleStatus

Enum: `confirmed`, `pending`, `retired`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "confirmed",
    "pending",
    "retired"
  ],
  "title": "RuleStatus"
}
```

</details>

### RuleStatusIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `status` | [RuleStatus](#rulestatus) | yes |  |  |
| `reason` | string | yes | minLength: `3`, maxLength: `2000` | Reason |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "status": {
      "$ref": "#/components/schemas/RuleStatus"
    },
    "reason": {
      "type": "string",
      "maxLength": 2000,
      "minLength": 3,
      "title": "Reason"
    }
  },
  "type": "object",
  "required": [
    "status",
    "reason"
  ],
  "title": "RuleStatusIn"
}
```

</details>

### SealCheckOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `document_id` | integer \| null | yes |  | Document Id |
| `cert_id` | string \| null | yes |  | Cert Id |
| `result` | string | yes |  | Result |
| `differences_json` | object[] | yes |  | Differences Json |
| `checked_at` | string (date-time) | yes |  | Checked At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "document_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Document Id"
    },
    "cert_id": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Cert Id"
    },
    "result": {
      "type": "string",
      "title": "Result"
    },
    "differences_json": {
      "items": {
        "additionalProperties": true,
        "type": "object"
      },
      "type": "array",
      "title": "Differences Json"
    },
    "checked_at": {
      "type": "string",
      "format": "date-time",
      "title": "Checked At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "document_id",
    "cert_id",
    "result",
    "differences_json",
    "checked_at"
  ],
  "title": "SealCheckOut"
}
```

</details>

### Severity

Enum: `info`, `low`, `medium`, `high`, `critical`

<details><summary>OpenAPI JSON</summary>

```json
{
  "type": "string",
  "enum": [
    "info",
    "low",
    "medium",
    "high",
    "critical"
  ],
  "title": "Severity"
}
```

</details>

### TokenOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `access_token` | string | yes |  | Access Token |
| `token_type` | string | no | default: `bearer` | Token Type |
| `user` | [app__schemas__auth__UserOut](#app__schemas__auth__userout) | yes |  |  |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "access_token": {
      "type": "string",
      "title": "Access Token"
    },
    "token_type": {
      "type": "string",
      "title": "Token Type",
      "default": "bearer"
    },
    "user": {
      "$ref": "#/components/schemas/app__schemas__auth__UserOut"
    }
  },
  "type": "object",
  "required": [
    "access_token",
    "user"
  ],
  "title": "TokenOut"
}
```

</details>

### TrustedKeyIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `bank_id` | string | yes | minLength: `1`, maxLength: `64` | Bank Id |
| `key_id` | string | yes | minLength: `1`, maxLength: `64` | Key Id |
| `public_key` | string | yes | minLength: `40`, maxLength: `128` | Public Key |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "bank_id": {
      "type": "string",
      "maxLength": 64,
      "minLength": 1,
      "title": "Bank Id"
    },
    "key_id": {
      "type": "string",
      "maxLength": 64,
      "minLength": 1,
      "title": "Key Id"
    },
    "public_key": {
      "type": "string",
      "maxLength": 128,
      "minLength": 40,
      "title": "Public Key"
    }
  },
  "type": "object",
  "required": [
    "bank_id",
    "key_id",
    "public_key"
  ],
  "title": "TrustedKeyIn"
}
```

</details>

### TrustedKeyOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `bank_id` | string | yes |  | Bank Id |
| `key_id` | string | yes |  | Key Id |
| `public_key` | string | yes |  | Public Key |
| `added_by` | integer | yes |  | Added By |
| `added_at` | string (date-time) | yes |  | Added At |
| `revoked_at` | string (date-time) \| null | yes |  | Revoked At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "bank_id": {
      "type": "string",
      "title": "Bank Id"
    },
    "key_id": {
      "type": "string",
      "title": "Key Id"
    },
    "public_key": {
      "type": "string",
      "title": "Public Key"
    },
    "added_by": {
      "type": "integer",
      "title": "Added By"
    },
    "added_at": {
      "type": "string",
      "format": "date-time",
      "title": "Added At"
    },
    "revoked_at": {
      "anyOf": [
        {
          "type": "string",
          "format": "date-time"
        },
        {
          "type": "null"
        }
      ],
      "title": "Revoked At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "bank_id",
    "key_id",
    "public_key",
    "added_by",
    "added_at",
    "revoked_at"
  ],
  "title": "TrustedKeyOut"
}
```

</details>

### UploadOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `document` | [DocumentOut](#documentout) | yes |  |  |
| `duplicate_of` | integer[] | yes |  | Duplicate Of |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "document": {
      "$ref": "#/components/schemas/DocumentOut"
    },
    "duplicate_of": {
      "items": {
        "type": "integer"
      },
      "type": "array",
      "title": "Duplicate Of"
    }
  },
  "type": "object",
  "required": [
    "document",
    "duplicate_of"
  ],
  "title": "UploadOut"
}
```

</details>

### UserIn

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `name` | string | yes | minLength: `1`, maxLength: `200` | Name |
| `email` | string | yes | maxLength: `320`, pattern: `^[^@\s]+@[^@\s]+$` | Email |
| `role` | [Role](#role) | yes |  |  |
| `unit` | string \| null | no |  | Unit |
| `institution_id` | integer \| null | no |  | Institution Id |
| `password` | string | yes | minLength: `12`, maxLength: `200` | Password |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "name": {
      "type": "string",
      "maxLength": 200,
      "minLength": 1,
      "title": "Name"
    },
    "email": {
      "type": "string",
      "maxLength": 320,
      "pattern": "^[^@\\s]+@[^@\\s]+$",
      "title": "Email"
    },
    "role": {
      "$ref": "#/components/schemas/Role"
    },
    "unit": {
      "anyOf": [
        {
          "type": "string",
          "maxLength": 64
        },
        {
          "type": "null"
        }
      ],
      "title": "Unit"
    },
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    },
    "password": {
      "type": "string",
      "maxLength": 200,
      "minLength": 12,
      "title": "Password"
    }
  },
  "type": "object",
  "required": [
    "name",
    "email",
    "role",
    "password"
  ],
  "title": "UserIn"
}
```

</details>

### ValidationError

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `loc` | string \| integer[] | yes |  | Location |
| `msg` | string | yes |  | Message |
| `type` | string | yes |  | Error Type |
| `input` | any | no |  | Input |
| `ctx` | object | no |  | Context |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "loc": {
      "items": {
        "anyOf": [
          {
            "type": "string"
          },
          {
            "type": "integer"
          }
        ]
      },
      "type": "array",
      "title": "Location"
    },
    "msg": {
      "type": "string",
      "title": "Message"
    },
    "type": {
      "type": "string",
      "title": "Error Type"
    },
    "input": {
      "title": "Input"
    },
    "ctx": {
      "type": "object",
      "title": "Context"
    }
  },
  "type": "object",
  "required": [
    "loc",
    "msg",
    "type"
  ],
  "title": "ValidationError"
}
```

</details>

### app__schemas__admin__UserOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `name` | string | yes |  | Name |
| `email` | string | yes |  | Email |
| `role` | string | yes |  | Role |
| `unit` | string \| null | yes |  | Unit |
| `institution_id` | integer \| null | yes |  | Institution Id |
| `is_active` | boolean | yes |  | Is Active |
| `created_at` | string (date-time) | yes |  | Created At |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "name": {
      "type": "string",
      "title": "Name"
    },
    "email": {
      "type": "string",
      "title": "Email"
    },
    "role": {
      "type": "string",
      "title": "Role"
    },
    "unit": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Unit"
    },
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    },
    "is_active": {
      "type": "boolean",
      "title": "Is Active"
    },
    "created_at": {
      "type": "string",
      "format": "date-time",
      "title": "Created At"
    }
  },
  "type": "object",
  "required": [
    "id",
    "name",
    "email",
    "role",
    "unit",
    "institution_id",
    "is_active",
    "created_at"
  ],
  "title": "UserOut"
}
```

</details>

### app__schemas__auth__UserOut

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `id` | integer | yes |  | Id |
| `name` | string | yes |  | Name |
| `email` | string | yes |  | Email |
| `role` | string | yes |  | Role |
| `unit` | string \| null | yes |  | Unit |
| `institution_id` | integer \| null | yes |  | Institution Id |

<details><summary>OpenAPI JSON</summary>

```json
{
  "properties": {
    "id": {
      "type": "integer",
      "title": "Id"
    },
    "name": {
      "type": "string",
      "title": "Name"
    },
    "email": {
      "type": "string",
      "title": "Email"
    },
    "role": {
      "type": "string",
      "title": "Role"
    },
    "unit": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Unit"
    },
    "institution_id": {
      "anyOf": [
        {
          "type": "integer"
        },
        {
          "type": "null"
        }
      ],
      "title": "Institution Id"
    }
  },
  "type": "object",
  "required": [
    "id",
    "name",
    "email",
    "role",
    "unit",
    "institution_id"
  ],
  "title": "UserOut"
}
```

</details>

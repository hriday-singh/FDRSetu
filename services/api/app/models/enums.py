"""Every status vocabulary in one place. Separate tracks per instrument, never one overloaded
word."""

from enum import StrEnum

from sqlalchemy import CheckConstraint


class Role(StrEnum):
    INSTITUTION = "institution"
    SCRUTINY = "scrutiny"  # maker
    APPROVER = "approver"  # checker
    CLEARANCE = "clearance"  # PGRC, Vigilance, grant bureaus (see user.unit)
    APPROVAL_BUREAU = "approval_bureau"
    COUNCIL = "council"
    ADMIN = "admin"
    AUDITOR = "auditor"


STAFF_ROLES = tuple(r for r in Role if r is not Role.INSTITUTION)


class Ownership(StrEnum):
    PRIVATE = "private"
    GOVERNMENT = "government"
    GOVERNMENT_AIDED = "government_aided"


class LandStatus(StrEnum):
    OWNED = "owned"
    LEASED_PRIVATE = "leased_private"
    LEASED_GOVERNMENT = "leased_government"
    MIXED = "mixed"


class ApplicationType(StrEnum):
    NEW_INSTITUTION = "new_institution"
    NEW_PROGRAMME = "new_programme"
    EXISTING = "existing"  # clause 1.3.3
    CONVERSION = "conversion"
    TOP_UP = "top_up"
    MERGER = "merger"


class Route(StrEnum):
    ONLINE_PAYMENT = "online_payment"
    LEGACY_FDR = "legacy_fdr"
    RPGF = "rpgf"


class ProcessingStatus(StrEnum):
    UPLOADED = "uploaded"
    EXTRACTING = "extracting"
    NEEDS_CORRECTION = "needs_correction"
    READY_FOR_REVIEW = "ready_for_review"


class ScreeningStatus(StrEnum):
    PENDING = "pending"
    NO_FLAGS = "no_flags"
    FLAGS_PRESENT = "flags_present"
    CANNOT_EVALUATE = "cannot_evaluate"


class ConfirmationStatus(StrEnum):
    UNCONFIRMED = "unconfirmed"
    SEAL_VALID = "seal_valid"
    CONFIRMED_SIMULATOR = "confirmed_simulator"
    CONFIRMED_MANUAL = "confirmed_manual"
    DISCREPANCY = "discrepancy"


class DecisionStatus(StrEnum):
    UNDECIDED = "undecided"
    ACCEPTED = "accepted"
    RETURNED = "returned"
    REJECTED = "rejected"


class LifecycleStatus(StrEnum):
    ACTIVE = "active"
    EXPIRING = "expiring"
    MATURED = "matured"
    RENEWED = "renewed"
    RELEASE_REQUESTED = "release_requested"
    CLEARED = "cleared"
    RELEASED = "released"
    CLOSED = "closed"


class DocKind(StrEnum):
    PAYMENT_RECEIPT = "payment_receipt"
    FDR_ADVICE = "fdr_advice"
    AFFIDAVIT_3 = "affidavit_3"
    AFFIDAVIT_6 = "affidavit_6"
    LOA_EOA = "loa_eoa"
    BANK_LETTER = "bank_letter"
    REQUEST_LETTER = "request_letter"
    OTHER = "other"


class OwnerType(StrEnum):
    INSTRUMENT = "instrument"
    APPLICATION = "application"
    RELEASE_CASE = "release_case"


class DocStatus(StrEnum):
    QUEUED = "queued"
    EXTRACTING = "extracting"
    DONE = "done"
    FAILED = "failed"


class ReviewStatus(StrEnum):
    OK = "ok"
    NEEDS_CORRECTION = "needs_correction"
    CORRECTED = "corrected"


class Severity(StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SealResult(StrEnum):
    SEAL_VALID = "seal_valid"
    SEAL_MISMATCH = "seal_mismatch"
    UNSEALED = "unsealed"
    UNKNOWN_ISSUER = "unknown_issuer"


class RuleStatus(StrEnum):
    CONFIRMED = "confirmed"
    PENDING = "pending"
    RETIRED = "retired"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Decision(StrEnum):
    ACCEPT = "accept"
    RETURN = "return"
    HOLD = "hold"  # hold for bank reply
    REFER = "refer"  # refer to the approving officer
    REJECT = "reject"


class DecisionState(StrEnum):
    FINAL = "final"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    SENT_BACK = "sent_back"


class ReviewWait(StrEnum):
    APPROVAL = "approval"
    BANK_REPLY = "bank_reply"


class ReleaseStatus(StrEnum):
    REQUESTED = "requested"
    BLOCKED = "blocked"  # a pre-check failed; fix and re-run
    AWAITING_CLEARANCES = "awaiting_clearances"
    AWAITING_ORDER = "awaiting_order"  # NOC (Approval Bureau) or sanction (Council)
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    SENDING = "sending"
    REFUSED = "refused"  # SimBank refused; reason shown, case stays open
    CLOSED = "closed"


class ClearanceOutcome(StrEnum):
    CLEARED = "cleared"
    OBJECTION = "objection"


class AlertStatus(StrEnum):
    OPEN = "open"
    ACKED = "acked"
    RESOLVED = "resolved"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


def check_in(column: str, values: type[StrEnum], nullable: bool = False) -> CheckConstraint:
    allowed = ", ".join(f"'{v.value}'" for v in values)
    expr = f"{column} IN ({allowed})"
    if nullable:
        expr = f"{column} IS NULL OR {expr}"
    return CheckConstraint(expr, name=f"{column}_valid")

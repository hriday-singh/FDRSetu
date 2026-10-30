"""Stage 7: review-priority flags and the priority itself. Points come from
rules/files/review_priority.json. Output is Low, Medium, High or Critical with the reasons.
Never a fraud percentage."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from app.models.enums import Priority, Route, Severity
from app.pipeline.findings import Finding
from app.rules.loader import RuleView

STAGE = "flags"

# Letter clause states that make a review flag, by severity.
_LETTER_SEVERITY = {
    "contradictory": Severity.HIGH,
    "absent": Severity.MEDIUM,
    "conditional": Severity.MEDIUM,
    "cannot_tell": Severity.LOW,
}


@dataclass(frozen=True)
class LetterClause:
    document_id: int
    clause_id: str
    state: str
    quoted_text: str | None
    page: int | None


def missing_documents(route: str, present_kinds: set[str], rule: RuleView) -> list[Finding]:
    expected: list[str] = rule.params.get(route, [])
    missing = [k for k in expected if k not in present_kinds]
    if not missing:
        return []
    return [
        Finding(
            STAGE,
            "missing_document",
            rule.ref,
            "missing",
            Severity.MEDIUM,
            "Missing document: " + ", ".join(m.replace("_", " ") for m in missing),
            {"missing": missing, "route": route, "rules": [rule.cite()]},
        )
    ]


def _compound(principal: Decimal, rate: Decimal, years: Decimal, per_year: int) -> Decimal:
    whole = int(years * per_year)
    frac = years * per_year - whole
    value = principal * (1 + rate / per_year) ** whole
    return value * (1 + rate / per_year * frac)  # simple interest on the broken period


def maturity_value(
    principal: int,
    rate: str | None,
    issue: date | None,
    maturity: date | None,
    stated: int | None,
    rule: RuleView,
) -> list[Finding]:
    """Advisory only. Flags a stated value outside every assumption's result plus the margin."""
    if not (rate and issue and maturity and stated and principal):
        return []
    p, r = Decimal(principal), Decimal(rate) / 100
    years = Decimal((maturity - issue).days) / Decimal(365)
    values = {
        "simple": p * (1 + r * years),
        "annual": _compound(p, r, years, 1),
        "quarterly": _compound(p, r, years, 4),
    }
    margin = Decimal(rule.params["margin_percent"]) / 100
    low, high = min(values.values()) * (1 - margin), max(values.values()) * (1 + margin)
    if low <= stated <= high:
        return []
    return [
        Finding(
            STAGE,
            "maturity_value_plausible",
            rule.ref,
            "outside_range",
            Severity.LOW,
            "Stated maturity value is outside the range of simple, annual and quarterly "
            "interest (advisory)",
            {
                "stated": stated,
                "computed": {k: int(v) for k, v in values.items()},
                "range": [int(low), int(high)],
                "assumptions": {
                    "principal": principal,
                    "rate_percent": rate,
                    "days": (maturity - issue).days,
                    "day_count": "actual/365",
                    "margin_percent": rule.params["margin_percent"],
                },
                "rules": [rule.cite()],
            },
        )
    ]


def lien(
    route: str,
    principal: int,
    lien_amount: int | None,
    beneficiary: str | None,
    required: int | None,
    letter_lien: int | None,
) -> list[Finding]:
    if route == Route.ONLINE_PAYMENT:
        return []
    out = []
    if not beneficiary or "aicte" not in beneficiary.lower().replace(".", ""):
        out.append(
            Finding(
                STAGE,
                "lien_beneficiary",
                "flags@1",
                "missing",
                Severity.HIGH,
                "AICTE is not recorded as the lien beneficiary",
                {"beneficiary": beneficiary},
            )
        )
    amounts = {"record": lien_amount, "letter": letter_lien}
    for source, amount in amounts.items():
        if amount is None:
            continue
        if amount < principal:
            out.append(
                Finding(
                    STAGE,
                    "partial_lien",
                    "flags@1",
                    "partial",
                    Severity.MEDIUM,
                    f"Lien amount ({source}) is below the deposit principal",
                    {"source": source, "lien_amount": amount, "principal": principal},
                )
            )
        if required is not None and amount < required:
            out.append(
                Finding(
                    STAGE,
                    "lien_below_required",
                    "flags@1",
                    "below_required",
                    Severity.HIGH,
                    f"Lien amount ({source}) is below the required deposit",
                    {"source": source, "lien_amount": amount, "required": required},
                )
            )
    return out


def letter(clauses: Sequence[LetterClause]) -> list[Finding]:
    out = []
    for c in clauses:
        severity = _LETTER_SEVERITY.get(c.state)
        if severity is None:
            continue
        if c.clause_id == "no_facility" and c.state == "contradictory":
            severity, message = Severity.CRITICAL, "Bank letter allows a loan or facility"
        else:
            message = f"Letter clause {c.clause_id.replace('_', ' ')}: {c.state.replace('_', ' ')}"
        out.append(
            Finding(
                "letter",
                f"letter_{c.clause_id}",
                "letter@1",
                c.state,
                severity,
                message,
                {"document_id": c.document_id, "quote": c.quoted_text, "page": c.page},
            )
        )
    return out


def broken_signatures(docs: Iterable[tuple[int, Mapping[str, Any] | None]]) -> list[Finding]:
    """Context only: an embedded PDF signature that no longer covers the file."""
    out = []
    for doc_id, meta in docs:
        for sig in (meta or {}).get("signatures") or []:
            if sig.get("error") or not sig.get("intact", True):
                out.append(
                    Finding(
                        STAGE,
                        "pdf_signature_broken",
                        "flags@1",
                        "broken",
                        Severity.MEDIUM,
                        "An embedded PDF signature does not verify (context note, not proof)",
                        {"document_id": doc_id, "signature": sig},
                    )
                )
    return out


def score(findings: Iterable[Finding], rule: RuleView) -> tuple[Priority, list[dict[str, Any]]]:
    """Sum the published points; any Critical finding makes the case Critical."""
    points: Mapping[str, int] = rule.params["points"]
    reasons: list[dict[str, Any]] = []
    total = 0
    critical = False
    for f in findings:
        if not f.is_flag:
            continue
        p = int(points[f.severity])
        total += p
        critical = critical or f.severity is Severity.CRITICAL
        reasons.append(
            {"rule_id": f.rule_id, "severity": f.severity, "points": p, "message": f.message}
        )
    reasons.sort(key=lambda r: -int(r["points"]))
    if critical and rule.params.get("any_critical_is_critical"):
        return Priority.CRITICAL, reasons
    for level in rule.params["levels"]:
        if total >= int(level["min_points"]):
            return Priority(level["level"]), reasons
    return Priority.LOW, reasons

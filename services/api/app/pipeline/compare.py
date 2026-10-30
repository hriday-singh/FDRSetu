"""Stage 3: typed submission against extracted values, field by field."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from rapidfuzz import fuzz

from app.models.enums import Severity
from app.pipeline import normalise as n
from app.pipeline.findings import Finding

STAGE = "compare"
VERSION = "compare@1"

KINDS = {
    "principal": "amount",
    "maturity_value": "amount",
    "lien_amount": "amount",
    "number": "number",
    "issue_date": "date",
    "maturity_date": "date",
    "ifsc": "exact",
    "rate": "rate",
    "holders": "name",
    "bank": "name",
    "branch": "name",
    "lien_beneficiary": "name",
}
STRICT = {"principal", "number", "issue_date", "maturity_date", "lien_amount"}
CRITICAL = {"principal", "number", "issue_date", "maturity_date", "holders"}


@dataclass(frozen=True)
class Extracted:
    document_id: int
    value: str  # normalised (or corrected) value
    raw: str


def _typed_str(name: str, typed: Any) -> str:
    if isinstance(typed, list):
        return "; ".join(typed)
    if isinstance(typed, date):
        return typed.isoformat()
    return str(typed)


def compare_value(
    name: str, typed: Any, ex: Extracted, match_min: int, review_min: int
) -> tuple[str, dict[str, Any]]:
    """Outcome: exact, normalised_match, possible_alias, mismatch, unreadable."""
    kind = KINDS[name]
    t = _typed_str(name, typed)
    if kind == "amount":
        try:
            return ("exact" if int(ex.value) == int(t) else "mismatch"), {}
        except ValueError:
            return "unreadable", {}
    if kind == "number":
        if ex.raw.strip() == t.strip() or ex.value == t:
            return "exact", {}
        same = n.normalise_number(ex.value) == n.normalise_number(t)
        return ("normalised_match" if same else "mismatch"), {}
    if kind == "date":
        parsed = n.parse_date(ex.raw) if ex.raw else None
        detail = {"ambiguous_format": bool(parsed and parsed.ambiguous)}
        if ex.value == t:
            return ("normalised_match" if detail["ambiguous_format"] else "exact"), detail
        if parsed and parsed.swapped and parsed.swapped.isoformat() == t:
            return "possible_alias", {**detail, "note": "day and month may be swapped"}
        return "mismatch", detail
    if kind == "exact":
        return ("exact" if ex.value.upper() == t.upper() else "mismatch"), {}
    if kind == "rate":
        try:
            return ("exact" if Decimal(ex.value) == Decimal(t) else "mismatch"), {}
        except InvalidOperation:
            return "unreadable", {}
    a, b = n.normalise_name(t), n.normalise_name(ex.value)
    if t == ex.value:
        return "exact", {}
    if a == b:
        return "normalised_match", {}
    score = round(fuzz.token_sort_ratio(a, b))
    shorter, longer = sorted((a, b), key=len)
    if len(shorter) >= 8 and longer.startswith(shorter):
        return "possible_alias", {"score": score, "note": "possible truncation"}
    if score >= match_min:
        return "normalised_match", {"score": score}
    if score >= review_min:
        return "possible_alias", {"score": score, "diff": [a, b]}
    return "mismatch", {"score": score}


def _severity(name: str, outcome: str) -> Severity:
    if outcome in ("exact", "normalised_match", "not_comparable"):
        return Severity.INFO
    if outcome == "possible_alias":
        return Severity.LOW
    if outcome == "unreadable":
        return Severity.MEDIUM if name in CRITICAL else Severity.LOW
    return Severity.HIGH if name in STRICT else Severity.MEDIUM


def run(
    typed: dict[str, Any],
    extracted: dict[str, list[Extracted]],
    has_evidence: bool,
    match_min: int,
    review_min: int,
) -> list[Finding]:
    """typed: the instrument record; extracted: field -> values from evidence documents."""
    out = []
    for name in KINDS:
        value, found = typed.get(name), extracted.get(name, [])
        if value in (None, [], ""):
            for ex in found:
                out.append(
                    Finding(
                        STAGE,
                        f"compare_{name}",
                        VERSION,
                        "not_comparable",
                        Severity.INFO,
                        f"{name}: on the document but not typed",
                        {"field": name, "document_id": ex.document_id, "extracted": ex.value},
                    )
                )
            continue
        if not found:
            if has_evidence and name in CRITICAL:
                out.append(
                    Finding(
                        STAGE,
                        f"compare_{name}",
                        VERSION,
                        "unreadable",
                        _severity(name, "unreadable"),
                        f"{name}: typed but not found on any evidence document",
                        {"field": name, "typed": _typed_str(name, value)},
                    )
                )
            continue
        for ex in found:
            outcome, detail = compare_value(name, value, ex, match_min, review_min)
            out.append(
                Finding(
                    STAGE,
                    f"compare_{name}",
                    VERSION,
                    outcome,
                    _severity(name, outcome),
                    f"{name}: {outcome.replace('_', ' ')}",
                    {
                        "field": name,
                        "document_id": ex.document_id,
                        "typed": _typed_str(name, value),
                        "extracted": ex.value,
                        "raw": ex.raw,
                        **detail,
                    },
                )
            )
    return out

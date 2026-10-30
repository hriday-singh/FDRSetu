"""Stage 6: required deposit from Table 1.4, exemptions first, doubling and (pending) concession.
Shows edition, clause, page, inputs and arithmetic. Never multiplies by intake or seats."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from app.models.enums import LandStatus, Severity
from app.pipeline.findings import Finding
from app.rules.loader import RuleView

STAGE = "amount"
LAKH_PAISE = 100_000 * 100


@dataclass(frozen=True)
class Facts:
    ownership: str
    land_status: str
    region_category: str | None
    women_only: bool
    pwd_only: bool
    inception_date: date | None
    academic_year: str
    application_type: str
    programmes: list[tuple[str, str]]  # (discipline, level)
    submitted_paise: int  # sum of every payment on the application (part payments)
    payments: int


@dataclass
class Result:
    outcome: str  # compliant | shortfall | over_deposited | cannot_determine | exempt
    required: int | None = None
    lines: list[str] = field(default_factory=list)
    cites: list[dict[str, Any]] = field(default_factory=list)
    human_review: list[str] = field(default_factory=list)
    penalty_preview: int | None = None


def lakh(paise: int | Decimal) -> str:
    v = Decimal(paise) / LAKH_PAISE
    return f"{v.normalize():f}"


def _completed_years(start: date, on: date) -> int:
    return on.year - start.year - ((on.month, on.day) < (start.month, start.day))


def _ay_start(academic_year: str, month_day: str) -> date:
    month, day = (int(x) for x in month_day.split("-"))
    return date(int(academic_year[:4]), month, day)


def evaluate(f: Facts, rules: Mapping[str, RuleView]) -> Result:
    r = Result("cannot_determine")
    table = rules["table_1_4"]
    r.cites.append(table.cite())

    # Exemptions first.
    gov = rules["exemption_government_new"]
    if (
        gov.on
        and f.ownership in gov.params["ownership"]
        and f.application_type in gov.params["application_type"]
    ):
        r.cites.append(gov.cite())
        r.outcome = "exempt"
        r.lines.append(f"{f.ownership} new institution: exempt ({gov.clause})")
        return r
    old = rules["exemption_existing_5y"]
    if old.on and f.application_type in old.params["application_type"]:
        r.cites.append(old.cite())
        if f.inception_date is None:
            r.human_review.append("Existing institution without an inception date")
            return r
        ref = _ay_start(f.academic_year, old.params["reference_day"])
        years = _completed_years(f.inception_date, ref)
        r.lines.append(
            f"Existing since {f.inception_date.isoformat()}: {years} completed years "
            f"on {ref.isoformat()}"
        )
        if years > old.params["years"]:
            r.outcome = "exempt"
            r.lines.append(f"More than {old.params['years']} years: exempt ({old.clause})")
            return r
        if years == old.params["years"]:
            r.human_review.append(f"Exactly {years} years: exemption is a human decision")
            return r

    if f.academic_year not in table.params["academic_years"]:
        r.lines.append(f"No confirmed edition covers academic year {f.academic_year}")
        return r
    if not f.programmes:
        r.lines.append("No programmes on the application")
        return r

    base = table.params["base_lakh"]
    cells = []
    for discipline, level in dict.fromkeys(f.programmes):  # each distinct pair once
        value = base.get(discipline, {}).get(level)
        if value is None:
            r.lines.append(f"{discipline} {level}: not applicable in Table 1.4")
            return r
        cells.append((discipline, level, int(value)))
    total = Decimal(sum(c[2] for c in cells))
    expr = " + ".join(str(c[2]) for c in cells)
    r.lines.append("Table 1.4: " + ", ".join(f"{d} {lv} = {v}" for d, lv, v in cells))

    review = rules["amount_human_review"]
    if review.on:
        if f.application_type in review.params["application_type"]:
            r.human_review.append(f"{f.application_type.replace('_', ' ')}: always reviewed")
        if review.params["multiple_programmes"] and len(cells) > 1:
            r.human_review.append("Multiple programmes: confirm the cells that apply")
        if review.params["mixed_land"] and f.land_status == LandStatus.MIXED:
            r.human_review.append("Mixed owned and leased land: confirm the multiplier")
        if r.human_review:
            r.cites.append(review.cite())

    multiplier, notes = Decimal(1), []
    leased = next(
        (
            rules[k]
            for k in ("leased_any_double", "leased_private_double")
            if rules[k].on and f.land_status in rules[k].params["land_status"]
        ),
        None,
    )
    if leased:
        multiplier *= Decimal(leased.params["multiplier"])
        notes.append(
            f"x {leased.params['multiplier']} ({f.land_status.replace('_', ' ')}, {leased.clause})"
        )
        r.cites.append(leased.cite())
    conc = rules["concession_50"]
    eligible = (
        f.region_category in conc.params["region_category"]
        or (f.women_only and conc.params["women_only"])
        or (f.pwd_only and conc.params["pwd_only"])
    )
    if eligible:
        r.cites.append(conc.cite())
        if conc.on:
            multiplier *= Decimal(conc.params["multiplier"])
            notes.append(f"x {conc.params['multiplier']} (concession, {conc.clause})")
        else:
            r.lines.append("Concession category, but the concession rule is pending: not applied")

    required_lakh = total * multiplier
    r.required = int(required_lakh * LAKH_PAISE)
    r.lines.append(
        f"Required = ({expr}) lakh {' '.join(notes)} = {lakh(r.required)} lakh".replace("  ", " ")
    )
    r.lines.append(f"Submitted = {lakh(f.submitted_paise)} lakh across {f.payments} payment(s)")

    if f.submitted_paise == r.required:
        r.outcome = "compliant"
    elif f.submitted_paise < r.required:
        r.outcome = "shortfall"
        penalty = rules["penalty_7_7"]
        r.penalty_preview = int(Decimal(r.required) * Decimal(penalty.params["percent"]) / 100)
        r.cites.append(penalty.cite())
        r.lines.append(
            f"Shortfall = {lakh(r.required - f.submitted_paise)} lakh; clause "
            f"{penalty.clause} penalty preview {penalty.params['percent']}% of "
            f"required = {lakh(r.penalty_preview)} lakh"
        )
    else:
        r.outcome = "over_deposited"
        r.lines.append(f"Over-deposited by {lakh(f.submitted_paise - r.required)} lakh (advisory)")
    return r


_SEVERITY = {
    "compliant": Severity.INFO,
    "exempt": Severity.INFO,
    "over_deposited": Severity.LOW,
    "shortfall": Severity.HIGH,
    "cannot_determine": Severity.MEDIUM,
}


def run(f: Facts, rules: Mapping[str, RuleView]) -> list[Finding]:
    r = evaluate(f, rules)
    version = ", ".join(c["rule"] for c in r.cites)
    evidence = {
        "required": r.required,
        "submitted": f.submitted_paise,
        "shortfall": (r.required - f.submitted_paise)
        if r.outcome == "shortfall" and r.required
        else None,
        "penalty_preview": r.penalty_preview,
        "arithmetic": r.lines,
        "rules": r.cites,
        "inputs": {
            "academic_year": f.academic_year,
            "application_type": f.application_type,
            "programmes": [list(p) for p in f.programmes],
            "ownership": f.ownership,
            "land_status": f.land_status,
            "region_category": f.region_category,
            "women_only": f.women_only,
            "pwd_only": f.pwd_only,
            "inception_date": f.inception_date,
        },
    }
    msg = r.lines[-1] if r.lines else r.outcome
    out = [
        Finding(STAGE, "required_deposit", version, r.outcome, _SEVERITY[r.outcome], msg, evidence)
    ]
    for reason in r.human_review:
        out.append(
            Finding(
                STAGE,
                "amount_human_review",
                version,
                "needs_human",
                Severity.MEDIUM,
                reason,
                {"rules": r.cites},
            )
        )
    return out

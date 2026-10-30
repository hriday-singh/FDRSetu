"""Stage 5: date checks. Date arithmetic only; never prediction."""

from dataclasses import dataclass
from datetime import date

from app.models.enums import Route, Severity
from app.pipeline import normalise as n
from app.pipeline.findings import Finding

STAGE = "dates"


@dataclass(frozen=True)
class DocDate:
    document_id: int
    field: str  # issue_date | maturity_date
    value: date
    raw: str


def run(
    *,
    route: str,
    issue: date | None,
    maturity: date | None,
    submitted_on: date,
    doc_dates: list[DocDate],
    holding_years: int,
    holding_ref: str,
    margin_days: int,
    in_renewal_chain: bool,
) -> list[Finding]:
    v = "dates@1"
    out: list[Finding] = []

    def flag(rule: str, sev: Severity, msg: str, **ev: object) -> None:
        out.append(
            Finding(
                STAGE, rule, v, "flag" if sev is not Severity.INFO else "info", sev, msg, dict(ev)
            )
        )

    if issue and issue > submitted_on:
        flag(
            "issue_after_submission",
            Severity.HIGH,
            "Issue date is after the submission date",
            issue_date=issue,
            submitted_on=submitted_on,
        )
    if issue and maturity and maturity <= issue:
        flag(
            "maturity_not_after_issue",
            Severity.HIGH,
            "Maturity date is not after issue date",
            issue_date=issue,
            maturity_date=maturity,
        )
    if maturity and maturity <= submitted_on:
        flag(
            "matured_at_submission",
            Severity.MEDIUM,
            "Instrument had matured when submitted",
            maturity_date=maturity,
            submitted_on=submitted_on,
        )

    for name in ("issue_date", "maturity_date"):
        values = {d.value for d in doc_dates if d.field == name}
        if len(values) > 1:
            flag(
                f"{name}_disagree",
                Severity.MEDIUM,
                f"Documents give different {name}s",
                values=sorted(x.isoformat() for x in values),
            )
    for d in doc_dates:
        parsed = n.parse_date(d.raw)
        if parsed and parsed.ambiguous:
            flag(
                "ambiguous_date_format",
                Severity.LOW,
                f"{d.field} '{d.raw}' could be read either way; day-first assumed",
                document_id=d.document_id,
                read_as=parsed.value,
                other=parsed.swapped,
            )

    if route != Route.ONLINE_PAYMENT and issue and maturity and maturity > issue:
        expected = n.add_years(issue, holding_years)
        diff = (maturity - expected).days
        if abs(diff) > margin_days:
            # A review flag, not a failure: the record may legitimately carry another tenure.
            out.append(
                Finding(
                    STAGE,
                    "tenure_vs_holding_period",
                    holding_ref,
                    "flag",
                    Severity.MEDIUM,
                    f"Tenure differs from the {holding_years}-year holding period by {diff} days",
                    {
                        "issue_date": issue,
                        "maturity_date": maturity,
                        "expected_maturity": expected,
                        "difference_days": diff,
                        "margin_days": margin_days,
                    },
                )
            )

    if in_renewal_chain:
        flag("renewal_in_chain", Severity.LOW, "Instrument is part of a renewal chain")
    for label, day in (("issue_date", issue), ("maturity_date", maturity)):
        if day and day.weekday() >= 5:
            flag(
                f"{label}_weekend",
                Severity.INFO,
                f"{label} falls on a weekend (information only)",
                date=day,
            )
    return out

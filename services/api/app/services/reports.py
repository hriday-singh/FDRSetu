"""Reports as CSV or PDF. Scoped like every other read, so an institution user sees only its own."""

import csv
import io
from collections.abc import Callable, Sequence
from typing import Any

import pymupdf
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.errors import not_found
from app.models import Alert, Instrument, ReleaseCase, User
from app.models.enums import AlertStatus
from app.repositories import scope_institution

# ponytail: built in the request, capped; move to a render_report job if reports grow past this
MAX_ROWS = 5000


def _instruments(actor: User) -> tuple[list[str], Select[Any], Callable[[Any], Sequence[Any]]]:
    cols = [
        "id", "institution_id", "route", "bank", "number", "principal_paise", "issue_date",
        "maturity_date", "lifecycle", "decision", "confirmation", "review_priority",
    ]  # fmt: skip
    stmt = scope_institution(select(Instrument), actor, Instrument.institution_id)

    def row(i: Instrument) -> Sequence[Any]:
        return [
            i.id, i.institution_id, i.route, i.bank, i.number, i.principal, i.issue_date,
            i.maturity_date, i.lifecycle_status, i.decision_status, i.confirmation_status,
            i.review_priority,
        ]  # fmt: skip

    return cols, stmt.order_by(Instrument.id), row


def _alerts(
    actor: User, kinds: list[str] | None = None
) -> tuple[list[str], Select[Any], Callable[[Any], Sequence[Any]]]:
    cols = ["id", "instrument_id", "kind", "severity", "level", "status", "due_date", "message"]
    stmt = scope_institution(
        select(Alert).join(Instrument, Instrument.id == Alert.instrument_id),
        actor,
        Instrument.institution_id,
    )
    if kinds:
        stmt = stmt.where(Alert.kind.in_(kinds), Alert.status != AlertStatus.RESOLVED)

    def row(a: Alert) -> Sequence[Any]:
        return [a.id, a.instrument_id, a.kind, a.severity, a.level, a.status, a.due_date, a.message]

    return cols, stmt.order_by(Alert.due_date, Alert.id), row


def _releases(actor: User) -> tuple[list[str], Select[Any], Callable[[Any], Sequence[Any]]]:
    cols = [
        "id", "instrument_id", "status", "penalty_paise", "balance_paise", "ack_status",
        "refusal_reason", "closed_at",
    ]  # fmt: skip
    stmt = scope_institution(
        select(ReleaseCase).join(Instrument, Instrument.id == ReleaseCase.instrument_id),
        actor,
        Instrument.institution_id,
    )

    def row(c: ReleaseCase) -> Sequence[Any]:
        return [
            c.id, c.instrument_id, c.status, c.penalty_amount, c.balance_amount, c.ack_status,
            c.refusal_reason, c.closed_at,
        ]  # fmt: skip

    return cols, stmt.order_by(ReleaseCase.id), row


REPORTS: dict[str, tuple[str, Callable[[User], Any]]] = {
    "instruments": ("Instrument register", _instruments),
    "alerts": ("Alert register", _alerts),
    "matured_unclaimed": ("Matured, not renewed or claimed", lambda a: _alerts(a, ["unclaimed"])),
    "releases": ("Release register", _releases),
}


def _cell(v: Any) -> str:
    s = "" if v is None else str(v)
    # Spreadsheet formula injection: a leading = + - @ would run as a formula.
    return f"'{s}" if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def build(session: Session, actor: User, name: str) -> tuple[str, list[str], list[list[str]]]:
    if name not in REPORTS:
        raise not_found("Report")
    title, make = REPORTS[name]
    cols, stmt, row = make(actor)
    rows = [[_cell(v) for v in row(x)] for x in session.scalars(stmt.limit(MAX_ROWS))]
    return title, cols, rows


def to_csv(cols: list[str], rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(cols)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")  # BOM so spreadsheet tools read UTF-8


def to_pdf(title: str, cols: list[str], rows: list[list[str]]) -> bytes:
    doc = pymupdf.open()
    lines = [" | ".join(cols), *(" | ".join(r) for r in rows)]
    per_page = 48
    for start in range(0, max(len(lines), 1), per_page):
        page = doc.new_page(width=842, height=595)  # A4 landscape
        page.insert_text((30, 30), f"FDR Setu - {title}", fontsize=13)
        page.insert_text(
            (30, 46),
            f"Generated {utcnow():%Y-%m-%d %H:%M} UTC. Prototype: synthetic data only.",
            fontsize=8,
        )
        y = 66.0
        for line in lines[start : start + per_page]:
            page.insert_text((30, y), line[:180], fontsize=7, fontname="cour")
            y += 10.5
    data: bytes = doc.tobytes()
    return data

"""Rules live in versioned JSON (app/rules/files). The `rule` table mirrors them and holds the live
status, so an admin can confirm a pending rule without a code change."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Rule
from app.models.enums import RuleStatus

FILES = Path(__file__).parent / "files"


@dataclass(frozen=True)
class RuleView:
    id: str
    name: str
    version: int
    edition: str
    amendment: str | None
    clause: str
    page: int | None
    status: str
    params: dict[str, Any]

    @property
    def ref(self) -> str:
        return f"{self.id}@{self.version}"

    @property
    def on(self) -> bool:
        return self.status == RuleStatus.CONFIRMED

    def cite(self) -> dict[str, Any]:
        """What every result carries: id, version, edition, clause, page, status."""
        return {
            "rule": self.ref,
            "edition": self.edition,
            "clause": self.clause,
            "page": self.page,
            "status": self.status,
            "amendment": self.amendment,
        }


@lru_cache
def load_files() -> tuple[dict[str, Any], ...]:
    return tuple(json.loads(p.read_text(encoding="utf-8")) for p in sorted(FILES.glob("*.json")))


def sync(session: Session) -> None:
    """Insert rules missing from the table; refresh parameters when the file version is newer.
    Never touches status: that is the admin's decision."""
    existing = {r.id: r for r in session.scalars(select(Rule))}
    for f in load_files():
        row = existing.get(f["id"])
        if row is not None and row.version >= f["version"]:
            continue
        values = {
            "name": f["name"],
            "version": f["version"],
            "edition": f["edition"],
            "amendment": f.get("amendment"),
            "effective_year": f.get("effective_year"),
            "source_clause": f["source"]["clause"],
            "source_page": f["source"].get("page"),
            "params_json": f["params"],
        }
        if row is None:
            session.add(Rule(id=f["id"], status=f["status"], **values))
        else:
            for k, v in values.items():
                setattr(row, k, v)
    session.flush()


def views(session: Session) -> dict[str, RuleView]:
    sync(session)
    return {r.id: to_view(r) for r in session.scalars(select(Rule))}


def to_view(r: Rule) -> RuleView:
    return RuleView(
        r.id,
        r.name,
        r.version,
        r.edition,
        r.amendment,
        r.source_clause,
        r.source_page,
        r.status,
        r.params_json,
    )

"""Queries. Institution users are scoped here, so a missing check in a route cannot leak data."""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.deps import PageParams
from app.models import User
from app.models.enums import Role


def paginate[T](session: Session, stmt: Select[T], page: PageParams) -> tuple[list[T], int]:
    total = session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(session.scalars(stmt.limit(page.limit).offset(page.offset)))
    return items, total


def scope_institution[T](stmt: Select[T], actor: User, column: Any) -> Select[T]:
    """Restrict an institution user to their own institution's rows."""
    if actor.role == Role.INSTITUTION:
        return stmt.where(column == actor.institution_id)
    return stmt

"""Maturity and holding-period tracking. Date arithmetic only: never call it prediction."""

from dataclasses import dataclass
from datetime import date, timedelta

from app.models.enums import LifecycleStatus, Severity

MATURITY_PREFIX = "maturity_"


def human_date(d: date) -> str:
    """Dates shown to people: 30 October 2026, never 2026-10-30."""
    return f"{d.day} {d:%B %Y}"


@dataclass(frozen=True)
class AlertSpec:
    kind: str
    due_date: date
    severity: Severity
    message: str


def status_for(maturity: date | None, today: date, expiring_within_days: int) -> LifecycleStatus:
    if maturity is None:  # online payments carry no maturity date
        return LifecycleStatus.ACTIVE
    if today >= maturity:
        return LifecycleStatus.MATURED
    if today >= maturity - timedelta(days=expiring_within_days):
        return LifecycleStatus.EXPIRING
    return LifecycleStatus.ACTIVE


def maturity_alert(maturity: date, today: date, windows: list[int]) -> AlertSpec | None:
    """The latest alert window that has opened, e.g. 30 days before maturity. Older windows are
    superseded, so an instrument accepted 20 days before maturity gets one alert, not four."""
    opened = [w for w in sorted(windows) if today >= maturity - timedelta(days=w)]
    if not opened:
        return None
    w = opened[0]
    if w == 0:
        return AlertSpec(
            f"{MATURITY_PREFIX}0d",
            maturity,
            Severity.HIGH,
            f"Matures today ({human_date(maturity)})",
        )
    severity = Severity.MEDIUM if w <= 90 else Severity.LOW
    return AlertSpec(
        f"{MATURITY_PREFIX}{w}d",
        maturity - timedelta(days=w),
        severity,
        f"Matures within {w} days, on {human_date(maturity)}",
    )


def follow_up_alerts(
    maturity: date,
    today: date,
    renewal_window_days: int,
    unclaimed_after_days: int,
    followed_up: bool,
) -> list[AlertSpec]:
    """Renewal expectation and matured-not-claimed. `followed_up` means a renewal, replacement
    or release request exists, which settles both."""
    if followed_up:
        return []
    out = []
    if today >= maturity - timedelta(days=renewal_window_days):
        out.append(
            AlertSpec(
                "renewal_due",
                maturity,
                Severity.MEDIUM,
                f"Renew, replace or release by {human_date(maturity)}",
            )
        )
    unclaimed_on = maturity + timedelta(days=unclaimed_after_days)
    if today >= unclaimed_on:
        out.append(
            AlertSpec(
                "unclaimed",
                unclaimed_on,
                Severity.HIGH,
                f"Matured on {human_date(maturity)} and not yet renewed or released",
            )
        )
    return out


def escalation_level(due: date, today: date, escalate_after_days: list[int]) -> int:
    """Level 1 institution user and scrutiny officer; 2 approving officer; 3 bureau head."""
    return 1 + sum(today >= due + timedelta(days=d) for d in sorted(escalate_after_days)[:2])

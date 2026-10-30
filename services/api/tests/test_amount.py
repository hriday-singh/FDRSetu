"""One test per Table 1.4 cell, exemption, doubling and concession branch, plus part payments."""

import json
from dataclasses import replace
from datetime import date

import pytest

from app.pipeline.amount import LAKH_PAISE, Facts, evaluate
from app.rules.loader import RuleView, load_files

RULES = {
    f["id"]: RuleView(
        f["id"],
        f["name"],
        f["version"],
        f["edition"],
        f.get("amendment"),
        f["source"]["clause"],
        f["source"].get("page"),
        f["status"],
        f["params"],
    )
    for f in load_files()
}
TABLE = json.loads(json.dumps(RULES["table_1_4"].params["base_lakh"]))
BASE = Facts(
    ownership="private",
    land_status="owned",
    region_category=None,
    women_only=False,
    pwd_only=False,
    inception_date=date(2020, 1, 1),
    academic_year="2026-27",
    application_type="new_institution",
    programmes=[("engineering", "ug")],
    submitted_paise=35 * LAKH_PAISE,
    payments=1,
)


def _confirm(*ids: str) -> dict[str, RuleView]:
    return {k: replace(v, status="confirmed") if k in ids else v for k, v in RULES.items()}


CELLS = [(d, lv, v) for d, levels in TABLE.items() for lv, v in levels.items()]


@pytest.mark.parametrize(("discipline", "level", "lakh"), CELLS)
def test_every_table_cell(discipline: str, level: str, lakh: int | None) -> None:
    f = replace(BASE, programmes=[(discipline, level)], submitted_paise=(lakh or 0) * LAKH_PAISE)
    r = evaluate(f, RULES)
    if lakh is None:
        assert r.outcome == "cannot_determine" and "not applicable" in r.lines[-1]
    else:
        assert r.outcome == "compliant" and r.required == lakh * LAKH_PAISE
        assert r.cites[0]["clause"] == "1.12 / Table 1.4" and r.cites[0]["page"] == 10


def test_plan_illustration_leased_shortfall_with_penalty() -> None:
    # Engineering UG + Management PG on private leased land: (35 + 15) x 2 = 100; 70 paid.
    f = replace(
        BASE,
        land_status="leased_private",
        programmes=[("engineering", "ug"), ("management", "pg")],
        submitted_paise=70 * LAKH_PAISE,
    )
    r = evaluate(f, RULES)
    assert r.outcome == "shortfall" and r.required == 100 * LAKH_PAISE
    assert r.penalty_preview == 10 * LAKH_PAISE
    assert any("(35 + 15) lakh x 2" in line and "= 100 lakh" in line for line in r.lines)
    assert "Multiple programmes: confirm the cells that apply" in r.human_review


def test_government_lease_doubles_only_when_pending_rule_confirmed() -> None:
    f = replace(BASE, land_status="leased_government")
    assert evaluate(f, RULES).required == 35 * LAKH_PAISE
    assert evaluate(f, _confirm("leased_any_double")).required == 70 * LAKH_PAISE


@pytest.mark.parametrize(
    "over", [{"region_category": "north_east"}, {"women_only": True}, {"pwd_only": True}]
)
def test_concession_stays_off_while_pending(over: dict[str, object]) -> None:
    f = replace(BASE, **over)  # type: ignore[arg-type]
    pending = evaluate(f, RULES)
    assert pending.required == 35 * LAKH_PAISE
    assert any("pending: not applied" in line for line in pending.lines)
    confirmed = evaluate(
        replace(f, submitted_paise=int(17.5 * LAKH_PAISE)), _confirm("concession_50")
    )
    assert confirmed.required == int(17.5 * LAKH_PAISE) and confirmed.outcome == "compliant"


@pytest.mark.parametrize("ownership", ["government", "government_aided"])
def test_government_new_institution_exempt(ownership: str) -> None:
    assert evaluate(replace(BASE, ownership=ownership), RULES).outcome == "exempt"


def test_government_new_programme_not_exempt() -> None:
    f = replace(BASE, ownership="government", application_type="new_programme")
    assert evaluate(f, RULES).outcome == "compliant"


@pytest.mark.parametrize(
    ("inception", "outcome", "human"),
    [
        (date(2020, 7, 1), "exempt", False),  # 6 completed years on 1 Jul 2026
        (date(2021, 7, 1), "cannot_determine", True),  # exactly 5
        (date(2021, 7, 2), "compliant", False),  # 4 completed years
    ],
)
def test_existing_institution_five_years(inception: date, outcome: str, human: bool) -> None:
    r = evaluate(replace(BASE, application_type="existing", inception_date=inception), RULES)
    assert r.outcome == outcome and bool(r.human_review) is human


def test_part_payments_summed_and_over_deposit() -> None:
    f = replace(BASE, submitted_paise=40 * LAKH_PAISE, payments=3)
    r = evaluate(f, RULES)
    assert r.outcome == "over_deposited" and "3 payment(s)" in r.lines[-2]


@pytest.mark.parametrize("kind", ["conversion", "top_up", "merger"])
def test_always_human_types(kind: str) -> None:
    assert evaluate(replace(BASE, application_type=kind), RULES).human_review


def test_mixed_land_and_unknown_year() -> None:
    assert evaluate(replace(BASE, land_status="mixed"), RULES).human_review
    assert evaluate(replace(BASE, academic_year="2030-31"), RULES).outcome == "cannot_determine"


def test_duplicate_programme_pairs_count_once() -> None:
    f = replace(BASE, programmes=[("engineering", "ug"), ("engineering", "ug")])
    assert evaluate(f, RULES).required == 35 * LAKH_PAISE

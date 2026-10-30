from datetime import date

import pytest

from app.models.enums import Severity
from app.pipeline import compare, dates, duplicates
from app.pipeline import normalise as n
from app.pipeline.classify import classify
from app.pipeline.extract import Extraction, Line
from app.pipeline.fields import parse_fields


@pytest.mark.parametrize(
    ("text", "paise"),
    [
        ("Rs. 15,00,000.00/-", 150000000),
        ("₹ 1,500,000", 150000000),
        ("INR 35,00,000.5", 350000050),
        ("Rs 500 only", 50000),
    ],
)
def test_amounts(text: str, paise: int) -> None:
    assert n.amount_to_paise(text) == paise


@pytest.mark.parametrize(
    ("text", "paise"),
    [
        ("Rupees Fifteen Lakh Only", 150000000),
        ("Rupees Fifteen Lakh and Fifty Paise Only", 150000050),
        (
            "One Crore Twenty-Three Lakh Forty Five Thousand Six Hundred Seventy Eight",
            12345678 * 100,
        ),
        ("Thirty Five Lakhs", 350000000),
    ],
)
def test_amount_in_words(text: str, paise: int) -> None:
    assert n.words_to_paise(text) == paise


def test_words_garbage_is_none() -> None:
    assert n.words_to_paise("Rupees banana only") is None
    assert n.words_to_paise("only") is None


def test_dates_explicit_and_ambiguous() -> None:
    assert n.parse_date("01 Jul 2024") == n.ParsedDate(date(2024, 7, 1), False, None)
    assert n.parse_date("2024-07-01").value == date(2024, 7, 1)  # type: ignore[union-attr]
    amb = n.parse_date("03/04/2026")
    assert (
        amb and amb.ambiguous and amb.value == date(2026, 4, 3) and amb.swapped == date(2026, 3, 4)
    )
    clear = n.parse_date("25/04/2026")
    assert clear and not clear.ambiguous
    assert n.parse_date("31/02/2026") is None
    assert n.add_years(date(2024, 2, 29), 10) == date(2034, 2, 28)


def test_identifiers() -> None:
    assert n.normalise_ifsc("SBIN000123") is None  # too short
    assert n.normalise_ifsc("SBINO001234") == "SBIN0001234"  # letter O fixed
    assert n.normalise_number("FD-000 123/4") == "FD0001234"
    assert n.normalise_number("000123") == "123"
    assert n.normalise_rate("7.5 % p.a.") == "7.50"
    assert n.normalise_name("Alpha & Beta  Trust.") == "alpha and beta trust"


def _lines(*rows: tuple[str, tuple[float, float, float, float]]) -> Extraction:
    return Extraction(lines=[Line(t, 1, b, 0.9, "ocr") for t, b in rows])


def test_fields_value_right_and_below() -> None:
    ex = _lines(
        ("FDR No", (50, 100, 100, 110)),
        ("AB/1234-5", (200, 100, 260, 110)),
        ("Date of Maturity", (50, 130, 150, 140)),
        ("01-Jul-2034", (50, 145, 120, 155)),
        ("Bank of Synthetica Annual Report", (50, 10, 300, 20)),
    )
    got = {f.name: f for f in parse_fields(ex)}
    assert got["number"].normalised == "AB/1234-5"
    assert got["maturity_date"].normalised == "2034-07-01"
    assert "bank" not in got  # a title is not a "Bank:" label


def test_classify() -> None:
    assert classify("AFFIDAVIT-6 the FDR was not mortgaged / renewed")[0] == "affidavit_6"
    assert classify("Hello world")[0] == "other"


def test_compare_outcomes() -> None:
    def ex(v: str, raw: str | None = None) -> compare.Extracted:
        return compare.Extracted(1, v, raw or v)

    assert compare.compare_value("principal", 100, ex("100"), 90, 75)[0] == "exact"
    assert compare.compare_value("principal", 100, ex("101"), 90, 75)[0] == "mismatch"
    assert compare.compare_value("number", "FD-0012", ex("FD0012"), 90, 75)[0] == "normalised_match"
    assert (
        compare.compare_value(
            "issue_date", date(2026, 3, 4), ex("2026-04-03", "03/04/2026"), 90, 75
        )[0]
        == "possible_alias"
    )
    assert (
        compare.compare_value(
            "holders", ["Alpha Trust & AICTE"], ex("ALPHA TRUST AND AICTE"), 90, 75
        )[0]
        == "normalised_match"
    )
    assert (
        compare.compare_value(
            "holders", ["Alpha Educational Trust Society"], ex("Alpha Educational Trust"), 90, 75
        )[1].get("note")
        == "possible truncation"
    )
    assert (
        compare.compare_value("bank", "Synthetic Bank", ex("Other Credit Union"), 90, 75)[0]
        == "mismatch"
    )


def test_compare_run_flags_missing_critical() -> None:
    out = compare.run(
        {"principal": 100, "number": "X1"},
        {"principal": [compare.Extracted(1, "100", "Rs 1")]},
        has_evidence=True,
        match_min=90,
        review_min=75,
    )
    by_rule = {f.rule_id: f for f in out}
    assert by_rule["compare_principal"].severity is Severity.INFO
    assert by_rule["compare_number"].outcome == "unreadable"


def _dates(**over: object) -> list[str]:
    kw: dict[str, object] = dict(
        route="legacy_fdr",
        issue=date(2024, 7, 1),
        maturity=date(2034, 7, 1),
        submitted_on=date(2024, 8, 1),
        doc_dates=[],
        holding_years=10,
        holding_ref="holding_period@1",
        margin_days=31,
        in_renewal_chain=False,
    )
    kw.update(over)
    return [f.rule_id for f in dates.run(**kw) if f.is_flag]  # type: ignore[arg-type]


def test_date_rules() -> None:
    assert _dates() == []
    assert "issue_after_submission" in _dates(submitted_on=date(2024, 6, 1))
    assert "tenure_vs_holding_period" in _dates(maturity=date(2032, 7, 1))
    assert "matured_at_submission" in _dates(submitted_on=date(2035, 1, 1))
    assert "renewal_in_chain" in _dates(in_renewal_chain=True)
    assert "tenure_vs_holding_period" not in _dates(
        route="online_payment", maturity=date(2025, 1, 1)
    )
    disagree = [
        dates.DocDate(1, "issue_date", date(2024, 7, 1), "01 Jul 2024"),
        dates.DocDate(2, "issue_date", date(2024, 7, 2), "02/07/2024"),
    ]
    flags = _dates(doc_dates=disagree)
    assert "issue_date_disagree" in flags and "ambiguous_date_format" in flags


def test_duplicates() -> None:
    common = dict(
        instrument_id=1,
        institution_id=10,
        chain_ids={1, 2},
        principal=5,
        issue_date=None,
        own_docs=[],
        other_docs=[],
        text_threshold=0.85,
        phash_max=6,
    )
    other = duplicates.run(key_matches=[duplicates.KeyMatch(9, 99, 5, None)], **common)  # type: ignore[arg-type]
    assert other[0].severity is Severity.HIGH and other[0].evidence["principal_equal"]
    chain = duplicates.run(key_matches=[duplicates.KeyMatch(2, 10, 5, None)], **common)  # type: ignore[arg-type]
    assert chain[0].outcome == "legitimate_repeat"

    text = "Fixed Deposit Advice FDR No SB991 Principal Rs 35,00,000 Alpha Trust 01 Jul 2024"
    rescan = text.replace("Advice", "Adv1ce")
    different = (
        text.replace("SB991", "SB123")
        .replace("35,00,000", "15,00,000")
        .replace("Alpha", "Gamma")
        .replace("01 Jul", "09 Mar")
    )
    common.update(own_docs=[duplicates.DocText(1, 1, text, None)])
    hit = duplicates.run(
        key_matches=[],
        **{
            **common,
            "other_docs": [  # type: ignore[arg-type]
                duplicates.DocText(5, 3, rescan, None)
            ],
        },
    )
    miss = duplicates.run(
        key_matches=[],
        **{
            **common,
            "other_docs": [  # type: ignore[arg-type]
                duplicates.DocText(6, 4, different, None)
            ],
        },
    )
    assert [f.rule_id for f in hit] == ["text_similarity"]
    assert miss == []

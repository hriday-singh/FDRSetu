"""Injected inconsistencies (PLAN 13). Each injection says how to change a clean submission and
which check results must appear. The test suite runs every one through the real pipeline."""

from dataclasses import dataclass, field
from typing import Any

LAKH = 100_000 * 100


@dataclass(frozen=True)
class Injection:
    name: str
    typed: dict[str, Any] = field(default_factory=dict)  # changes to what the institution types
    printed: dict[str, str] = field(default_factory=dict)  # changes to the printed advice
    sealed: bool = True  # print the SimBank QR
    expect: frozenset[str] = frozenset()  # rule ids that must be flagged


INJECTIONS = [
    Injection(
        "changed_principal_digit",
        printed={"Principal Amount": "Rs. 38,00,000/-"},
        expect=frozenset({"compare_principal", "seal_check"}),
    ),
    Injection(
        "shifted_date",
        printed={"Date of Maturity": "01 Jul 2035"},
        expect=frozenset({"compare_maturity_date", "seal_check"}),
    ),
    Injection(
        "wrong_maturity_value",
        typed={"maturity_value": 95 * LAKH},
        expect=frozenset({"maturity_value_plausible", "compare_maturity_value"}),
    ),
    Injection(
        "swapped_holder",
        printed={"Depositor Names": "Gamma Welfare Society, AICTE"},
        expect=frozenset({"compare_holders", "seal_check"}),
    ),
    Injection(
        "aicte_missing_as_beneficiary",
        typed={"lien_beneficiary": "Synthetic Bank"},
        expect=frozenset({"lien_beneficiary"}),
    ),
    Injection(
        "partial_lien",
        typed={"lien_amount": 20 * LAKH},
        expect=frozenset({"partial_lien"}),
    ),
    Injection("unsealed_document", sealed=False, expect=frozenset()),  # info only, never a fail
]

# PLAN 13 items covered elsewhere or not covered:
#   reused number across institutions, near-identical rescan -> tests/test_pipeline_e2e.py and
#   tests/test_injections.py (duplicates); missing document -> required_documents flag;
#   edited sealed certificate -> seal mismatch tests.
#   unsigned affidavit -> NOT COVERED: needs signature detection on scans.
NOT_COVERED = ["unsigned_affidavit"]

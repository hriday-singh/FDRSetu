"""Labelled synthetic bank letters for the letter check (PLAN 7 and 13).

Each letter mixes, per clause, a present, conditional, contradictory or absent phrasing, with
several wordings each. Labels come from the generator, not from two human labellers; a
hand-labelled set is still needed before quoting any precision or recall outside the Test Lab."""

import random
from dataclasses import dataclass

AMOUNT = "Rs. 35,00,000/-"

# clause id -> state -> wordings
PHRASES: dict[str, dict[str, list[str]]] = {
    "identity_beneficiary": {
        "present": [
            "Fixed Deposit No. {n} for {amt} is held in favour of AICTE.",
            "The above deposit names the All India Council for Technical Education as beneficiary.",
            "AICTE is the sole beneficiary of deposit No. {n}.",
        ],
        "conditional": [
            "The deposit No. {n} is held in favour of AICTE, subject to the terms of the bank.",
        ],
    },
    "lien_recorded": {
        "present": [
            "A lien for {amt} has been marked in our records.",
            "We have noted the lien on this deposit in the branch records.",
            "The lien stands recorded in our books.",
        ],
        "conditional": ["A lien has been marked on the deposit unless the depositor repays dues."],
        "contradictory": ["The lien on the deposit has been removed at the request of the trust."],
    },
    "payable_on_demand": {
        "present": [
            "The deposit is payable on demand to AICTE without reference to the depositor.",
            "The amount will be payable on first demand by AICTE.",
        ],
        "conditional": ["The deposit is payable on demand, subject to dues payable to the bank."],
        "contradictory": [
            "The consent of the depositor is required before any payment.",
            "The deposit carries a lock-in period of three years.",
        ],
    },
    "no_other_clearance": {
        "present": [
            "No other clearance is required for premature encashment.",
            "No further permission is needed to encash the deposit before maturity.",
        ],
        "conditional": [
            "No other clearance is required, provided that the dues of the bank are settled."
        ],
        "contradictory": [
            "Approval from the controlling office is required before premature payment."
        ],
    },
    "no_facility": {
        "present": [
            "No loan, overdraft or other facility will be granted against the deposit.",
            "The bank shall not grant any loan or advance against this deposit.",
            "No credit facility has been or will be allowed against the deposit.",
        ],
        "conditional": ["No loan will be granted against the deposit except with our approval."],
        "contradictory": [
            "However, an overdraft may be granted to the depositor on request.",
            "A loan can be availed against the deposit by the depositor.",
        ],
    },
    "verified_authentic": {
        "present": [
            "The deposit has been verified from our branch records and is genuine.",
            "We confirm that the instrument is authentic.",
        ],
        "conditional": ["The deposit is genuine, subject to realisation of the cheque."],
        "contradictory": ["The instrument could not be verified from our records."],
    },
    "no_set_off": {
        "present": [
            "There is no right of set-off against other liabilities of the depositor.",
            "The bank will not exercise any right of set-off on this deposit.",
            "The deposit is not subject to any set-off.",
        ],
        "conditional": ["There is no right of set-off, unless required by law."],
        "contradictory": [
            "The bank reserves the right of set-off against dues of the depositor.",
            "The deposit may be adjusted against other loans of the depositor.",
        ],
    },
    "release_on_instruction": {
        "present": [
            "The deposit will be released only on the written instruction of AICTE.",
            "The lien will be discharged only upon written advice from AICTE.",
        ],
        "conditional": [
            "The deposit will be released only on the written instruction of AICTE, subject to "
            "clearance of our dues."
        ],
        "contradictory": ["The deposit may be closed on request of the depositor."],
    },
}

FILLER = [
    "This letter is issued at the request of the institution.",
    "Interest is credited quarterly.",
    "Please quote our reference in all correspondence.",
]


@dataclass(frozen=True)
class Letter:
    lines: list[str]
    labels: dict[str, str]  # clause id -> expected state


def corpus(count: int = 60, seed: int = 26265) -> list[Letter]:
    """Deterministic: the same seed gives the same letters. About half the clauses in each
    letter are left present; the rest are weakened, contradicted or dropped."""
    rng = random.Random(seed)  # noqa: S311 - test data, not security
    out = []
    for i in range(count):
        labels: dict[str, str] = {}
        lines = ["SYNTHETIC TEST DATA - SimBank (simulated)", "Lien Confirmation Letter"]
        for clause, states in PHRASES.items():
            choice = "present" if rng.random() < 0.5 else rng.choice([*states, "absent"])
            labels[clause] = choice
            if choice != "absent":
                lines.append(rng.choice(states[choice]).format(n=f"SB{i:010d}", amt=AMOUNT))
        lines.append(rng.choice(FILLER))
        body = lines[2:]
        rng.shuffle(body)
        out.append(Letter([*lines[:2], *body], labels))
    return out

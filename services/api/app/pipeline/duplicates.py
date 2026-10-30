"""Stage 4: duplicates by structured key, text similarity and page image hash.
Exact file hash is flagged at intake."""

import re
from dataclasses import dataclass
from datetime import date

import imagehash
from rapidfuzz import fuzz

from app.models.enums import Severity
from app.pipeline.findings import Finding

STAGE = "duplicates"
VERSION = "duplicates@1"

# Labels, template words and watermark carry no identity; strip them before comparing text.
BOILERPLATE = set(
    """a an and of the in to for on by with is are be this that as at or from
    bank branch ifsc fdr fd no number date issue maturity value amount principal words rupees
    rs inr only rate interest p.a pa deposit fixed term advice certificate id depositor
    depositors holder holders name names lien favour favor payout cumulative quarterly monthly
    simbank simulated demonstration synthetic test data issued simulator not real instrument
    payable demand consent loan overdraft facility allowed against set off other liabilities
    release written beneficiary held under above it without depositor's""".split()
)


@dataclass(frozen=True)
class KeyMatch:
    instrument_id: int
    institution_id: int
    principal: int
    issue_date: date | None


@dataclass(frozen=True)
class DocText:
    document_id: int
    owner_id: int
    text: str | None
    phash: str | None


def strip_boilerplate(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return " ".join(w for w in words if w not in BOILERPLATE)


def run(
    *,
    instrument_id: int,
    institution_id: int,
    chain_ids: set[int],
    principal: int,
    issue_date: date | None,
    key_matches: list[KeyMatch],
    own_docs: list[DocText],
    other_docs: list[DocText],
    text_threshold: float,
    phash_max: int,
) -> list[Finding]:
    out: list[Finding] = []
    for m in key_matches:
        support = {
            "principal_equal": m.principal == principal,
            "issue_date_equal": m.issue_date == issue_date,
        }
        ev = {"other_instrument_id": m.instrument_id, **support}
        if m.institution_id != institution_id:
            out.append(
                Finding(
                    STAGE,
                    "structured_key_other_institution",
                    VERSION,
                    "duplicate",
                    Severity.HIGH,
                    "Same bank and instrument number is on another institution",
                    ev,
                )
            )
        elif m.instrument_id in chain_ids:
            out.append(
                Finding(
                    STAGE,
                    "structured_key_chain",
                    VERSION,
                    "legitimate_repeat",
                    Severity.INFO,
                    "Same key within this instrument's own chain",
                    ev,
                )
            )
        else:
            out.append(
                Finding(
                    STAGE,
                    "structured_key_same_institution",
                    VERSION,
                    "duplicate",
                    Severity.MEDIUM,
                    "Same bank and instrument number recorded twice",
                    ev,
                )
            )

    for mine in own_docs:
        mine_text = strip_boilerplate(mine.text) if mine.text else ""
        mine_hash = imagehash.hex_to_hash(mine.phash) if mine.phash else None
        for other in other_docs:
            if mine_text and other.text:
                score = fuzz.token_sort_ratio(mine_text, strip_boilerplate(other.text)) / 100
                if score >= text_threshold:
                    out.append(
                        Finding(
                            STAGE,
                            "text_similarity",
                            VERSION,
                            "duplicate_candidate",
                            Severity.MEDIUM,
                            f"Document text is {score:.0%} similar to a document on another record",
                            {
                                "document_id": mine.document_id,
                                "other_document_id": other.document_id,
                                "other_instrument_id": other.owner_id,
                                "score": round(score, 3),
                                "threshold": text_threshold,
                            },
                        )
                    )
            if mine_hash is not None and other.phash:
                distance = mine_hash - imagehash.hex_to_hash(other.phash)
                if distance <= phash_max:
                    out.append(
                        Finding(
                            STAGE,
                            "image_similarity",
                            VERSION,
                            "candidate",
                            Severity.INFO,
                            "Page image looks similar (candidate only, not proof)",
                            {
                                "document_id": mine.document_id,
                                "other_document_id": other.document_id,
                                "distance": int(distance),
                                "max_distance": phash_max,
                            },
                        )
                    )
    return out

"""Document type by keyword anchors with a score. Below the threshold it is 'other' for a human."""

import re

from app.models.enums import DocKind

THRESHOLD = 2.0

ANCHORS: dict[DocKind, list[tuple[str, float]]] = {
    DocKind.AFFIDAVIT_3: [
        (r"affidavit", 1),
        (r"affidavit\s*[-–]?\s*3\b", 2),
        (r"ten\s*\(?10\)?\s*years|10\s*years", 1),
        (r"security deposit", 1),
        (r"forfeit", 1),
    ],
    DocKind.AFFIDAVIT_6: [
        (r"affidavit", 1),
        (r"affidavit\s*[-–]?\s*6\b", 2),
        (r"not\s+(?:been\s+)?mortgaged", 2),
        (r"release", 1),
    ],
    DocKind.FDR_ADVICE: [
        (r"term\s+deposit|fixed\s+deposit", 2),
        (r"\bfdr\b|\bfd\s+no", 1),
        (r"date\s+of\s+maturity|maturity\s+date", 1),
        (r"maturity\s+value", 1),
        (r"rate\s+of\s+interest", 1),
        (r"deposit\s+advice|certificate", 1),
    ],
    DocKind.PAYMENT_RECEIPT: [
        (r"receipt", 1),
        (r"transaction\s+(?:id|no|number|reference)", 2),
        (r"\butr\b", 1),
        (r"payment\s+(?:successful|received|status)", 2),
    ],
    DocKind.LOA_EOA: [
        (r"letter\s+of\s+approval", 3),
        (r"extension\s+of\s+approval", 3),
        (r"\b(?:loa|eoa)\b", 1),
    ],
    DocKind.BANK_LETTER: [
        (r"\blien\b", 1),
        (r"in\s+favou?r\s+of", 1),
        (r"we\s+(?:hereby\s+)?(?:confirm|certify)", 2),
        (r"branch\s+manager", 1),
    ],
    DocKind.REQUEST_LETTER: [
        (r"request", 1),
        (r"release\s+of\s+(?:the\s+)?(?:fdr|security)", 2),
        (r"\bsubject\b|\bsub\s*:", 1),
    ],
}


def classify(text: str) -> tuple[DocKind, float]:
    t = text.lower()
    scores = {
        kind: sum(weight for pattern, weight in anchors if re.search(pattern, t))
        for kind, anchors in ANCHORS.items()
    }
    kind, score = max(scores.items(), key=lambda kv: kv[1])
    return (kind, float(score)) if score >= THRESHOLD else (DocKind.OTHER, float(score))

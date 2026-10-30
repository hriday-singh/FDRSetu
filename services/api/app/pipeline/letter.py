"""Stage 8: bank letter protection check. Deterministic and rule-based: the clause library lives in
rules/files/letter_clauses.json. Results are present, absent, conditional, contradictory or
cannot_tell, each with the quoted sentence. A proposed policy check, never "certified"."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from app.pipeline.normalise import amount_to_paise

VERSION = "letter@1"

PRESENT, ABSENT, CONDITIONAL, CONTRADICTORY, CANNOT_TELL = (
    "present",
    "absent",
    "conditional",
    "contradictory",
    "cannot_tell",
)

_SPLIT = re.compile(r"(?<=[.;:!?])\s+")
# "Rs. 35,00,000" or "FDR No. 12" do not end a sentence.
_ABBREV = re.compile(r"(?i)\b(rs|no|nos|dt|ltd|viz|p\.a|sr|st|a/c)\.$")
_LIEN_AMOUNT = re.compile(
    r"(?i)\blien\b[^;]{0,80}?((?:rs\.?|inr|₹)\s*[\d,]+(?:\.\d{1,2})?(?:\s*/-)?)"
)


@dataclass(frozen=True)
class TextLine:
    text: str
    page: int
    confidence: float


@dataclass(frozen=True)
class Sentence:
    text: str  # as written, for quoting
    norm: str  # lower case, single spaces, "&" as "and"
    page: int
    confidence: float  # lowest OCR confidence of the lines it came from


@dataclass(frozen=True)
class ClauseResult:
    clause_id: str
    title: str
    basis: str
    state: str
    quoted_text: str | None
    page: int | None
    rule_hit: str | None


@dataclass(frozen=True)
class LetterCheck:
    clauses: list[ClauseResult]
    lien_amount: int | None  # paise, if the letter states one

    @property
    def overall(self) -> str:
        """Never "certified" or "compliant"."""
        return "all_present" if all(c.state == PRESENT for c in self.clauses) else "needs_review"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("&", " and ").replace("’", "'")).strip().lower()


def sentences(lines: Sequence[TextLine]) -> list[Sentence]:
    """Join lines page by page, split into sentences, keep the page and the weakest confidence."""
    out: list[Sentence] = []
    for page in sorted({line.page for line in lines}):
        spans: list[tuple[int, int, float]] = []
        text = ""
        for line in (x for x in lines if x.page == page):
            start = len(text)
            text += line.text.strip() + " "
            spans.append((start, len(text), line.confidence))
        parts: list[str] = []
        for part in _SPLIT.split(text):
            if parts and _ABBREV.search(parts[-1]):
                parts[-1] = f"{parts[-1]} {part}"
            else:
                parts.append(part)
        pos = 0
        for part in parts:
            start = text.find(part, pos)
            end = start + len(part)
            pos = end
            if not part.strip() or start < 0:
                continue
            conf = min((c for s, e, c in spans if s < end and e > start), default=1.0)
            out.append(Sentence(part.strip(), _norm(part), page, conf))
    return out


def _find(patterns: list[str], sentence: Sentence) -> list[tuple[int, re.Match[str]]]:
    hits: list[tuple[int, re.Match[str]]] = []
    for i, pattern in enumerate(patterns):
        hits.extend((i, m) for m in re.finditer(pattern, sentence.norm))
    return hits


def check_clause(
    clause: dict[str, Any], sents: list[Sentence], params: dict[str, Any]
) -> ClauseResult:
    cid = clause["id"]
    positive: tuple[Sentence, str] | None = None
    contradict: tuple[Sentence, str] | None = None
    for s in sents:
        pos_hits = _find(clause["positive"], s)
        # A "contradiction" inside a positive phrase is the positive phrase itself, e.g.
        # "right of set-off" inside "no right of set-off".
        covered = [(m.start(), m.end()) for _, m in pos_hits]
        for i, m in _find(clause["contradict"], s):
            if not any(a <= m.start() and m.end() <= b for a, b in covered):
                contradict = contradict or (s, f"{cid}.contradict[{i}]")
        if pos_hits and positive is None:
            positive = (s, f"{cid}.positive[{pos_hits[0][0]}]")

    def result(
        state: str, hit: tuple[Sentence, str] | None, rule: str | None = None
    ) -> ClauseResult:
        return ClauseResult(
            cid,
            clause["title"],
            clause["basis"],
            state,
            hit[0].text if hit else None,
            hit[0].page if hit else None,
            rule or (hit[1] if hit else None),
        )

    # The whole letter is searched for a cancelling statement, wherever it sits.
    if contradict is not None:
        return result(CONTRADICTORY, contradict)
    if positive is None:
        return result(ABSENT, None)
    sentence = positive[0]
    if clause["negation"] and sentence.confidence < float(params["min_confidence_for_negation"]):
        # Unclear OCR on a negation is never "present".
        return result(CANNOT_TELL, positive, f"{positive[1]}:low_confidence")
    for word in params["weakening"]:
        # "not subject to any set-off" is a protection, not a weakening.
        if re.search(rf"(?<!\bnot )\b{re.escape(word)}\b", sentence.norm):
            return result(CONDITIONAL, positive, f"weakening:{word}")
    return result(PRESENT, positive)


def lien_amount(sents: list[Sentence]) -> int | None:
    for s in sents:
        m = _LIEN_AMOUNT.search(s.text)
        if m:
            return amount_to_paise(m.group(1))
    return None


def run(lines: Sequence[TextLine], params: dict[str, Any]) -> LetterCheck:
    sents = sentences(lines)
    return LetterCheck(
        [check_clause(c, sents, params) for c in params["clauses"]],
        lien_amount(sents),
    )

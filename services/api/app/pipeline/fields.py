"""Field parser: find a label anchor, take the value on the same line, to the right or below,
then normalise. Field names follow the Affidavit-4 table."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from app.pipeline import normalise as n
from app.pipeline.extract import Extraction, Line

CRITICAL = ("principal", "issue_date", "maturity_date", "number", "holders")
FALLBACK_PENALTY = 0.8


@dataclass(frozen=True)
class Field:
    name: str
    raw: str
    normalised: str
    page: int | None
    box: tuple[float, float, float, float] | None
    confidence: float
    method: str


def _amount(v: str) -> str | None:
    return str(p) if re.search(r"\d", v) and (p := n.amount_to_paise(v)) is not None else None


def _words(v: str) -> str | None:
    return str(p) if (p := n.words_to_paise(v)) is not None else None


def _date(v: str) -> str | None:
    return d.value.isoformat() if (d := n.parse_date(v)) else None


def _number(v: str) -> str | None:
    m = re.search(r"[A-Za-z0-9][A-Za-z0-9\-/]{3,}", v)
    return m[0] if m and re.search(r"\d", m[0]) else None


def _rate(v: str) -> str | None:
    r = n.normalise_rate(v)
    return r if r and float(r) <= 25 else None


def _text(v: str) -> str | None:
    v = v.strip(" :-–.")
    return v if re.search(r"[A-Za-z]{2}", v) else None


def _holders(v: str) -> str | None:
    t = _text(v)
    return "; ".join(n.split_holders(t)) if t else None


Parser = Callable[[str], str | None]

# Most specific first. Labels are anchored at the start of a line; name-like fields also need a
# separator so a title such as "Bank of X" is not read as "bank = of X".
_LEAD = r"^\W*(?:\d+[.)]\s*)?"
_SEP = r"(?=\s*[:\-–]|\s*$)"
SPECS: list[tuple[str, str, Parser, bool]] = [
    ("amount_words", r"(?:amount\s+)?\(?in\s+words\)?|rupees\s+in\s+words", _words, False),
    ("maturity_value", r"maturity\s+(?:value|amount)", _amount, False),
    ("maturity_date", r"date\s+of\s+maturity|maturity\s+date|due\s+date", _date, False),
    (
        "issue_date",
        r"date\s+of\s+(?:issue|deposit|payment|transaction)"
        r"|(?:issue|deposit|value|payment|transaction)\s+date",
        _date,
        False,
    ),
    ("lien_amount", r"lien\s+amount", _amount, False),
    (
        "lien_beneficiary",
        r"lien\s+(?:in\s+favou?r\s+of|marked\s+(?:in\s+favou?r\s+of|to)"
        r"|beneficiary|holder)",
        _text,
        True,
    ),
    (
        "principal",
        r"principal(?:\s+amount)?|deposit\s+amount|amount\s+(?:deposited|paid)"
        r"|amount(?!\s+\(?in\s+words)",
        _amount,
        False,
    ),
    ("rate", r"rate\s+of\s+interest|interest\s+rate|roi|rate", _rate, False),
    (
        "ifsc",
        r"ifsc(?:\s+code)?",
        lambda v: n.normalise_ifsc(v.split()[0]) if v.split() else None,
        False,
    ),
    (
        "number",
        r"(?:fdr|fd|term\s+deposit|deposit|receipt|account|a/c|instrument)\s*"
        r"(?:no\.?|number|#)|transaction\s*(?:id|no\.?|number|ref(?:erence)?)"
        r"|utr(?:\s*no\.?)?",
        _number,
        False,
    ),
    (
        "holders",
        r"(?:name\s+of\s+(?:the\s+)?)?(?:depositors?|holders?|account\s+holders?)"
        r"(?:\s+names?)?|in\s+the\s+name\s+of",
        _holders,
        True,
    ),
    ("branch", r"branch(?:\s+name)?", _text, True),
    ("bank", r"(?:name\s+of\s+(?:the\s+)?)?bank(?:\s+name)?", _text, True),
    (
        "payout",
        r"(?:interest\s+)?payout(?:\s+(?:type|mode))?|interest\s+payment"
        r"|mode\s+of\s+interest",
        _text,
        True,
    ),
]
_COMPILED = [
    (name, re.compile(_LEAD + f"(?:{label})" + (_SEP if sep else r"\b"), re.I), parse)
    for name, label, parse, sep in SPECS
]


def _is_label(line: Line) -> bool:
    return any(rx.search(line.text) for _, rx, _ in _COMPILED)


def _neighbours(label: Line, lines: list[Line]) -> list[Line]:
    """Value candidates: same row to the right (nearest first), then the line just below."""
    x0, y0, x1, y1 = label.box
    height = max(y1 - y0, 1.0)
    mid = (y0 + y1) / 2
    same_page = [ln for ln in lines if ln.page == label.page and ln is not label]
    right = sorted(
        (
            ln
            for ln in same_page
            if abs((ln.box[1] + ln.box[3]) / 2 - mid) < height * 0.6 and ln.box[0] >= x1 - 2
        ),
        key=lambda ln: ln.box[0],
    )
    below = sorted(
        (
            ln
            for ln in same_page
            if y1 - 2 <= ln.box[1] <= y1 + 2 * height and ln.box[0] < x1 and ln.box[2] > x0
        ),
        key=lambda ln: ln.box[1],
    )
    return [ln for ln in right[:1] + below[:1] if not _is_label(ln)]


def parse_fields(ex: Extraction) -> list[Field]:
    found: dict[str, Field] = {}
    for name, rx, parse in _COMPILED:
        for line in ex.lines:
            m = rx.search(line.text)
            if not m:
                continue
            rest = line.text[m.end() :].lstrip(" :-–.")
            if rest and (value := parse(rest)) is not None:
                found[name] = Field(
                    name, rest, value, line.page, line.box, line.confidence, line.method
                )
                break
            hit = next(
                (
                    (nb, v)
                    for nb in _neighbours(line, ex.lines)
                    if (v := parse(nb.text)) is not None
                ),
                None,
            )
            if hit:
                nb, value = hit
                found[name] = Field(
                    name,
                    nb.text,
                    value,
                    nb.page,
                    nb.box,
                    min(line.confidence, nb.confidence),
                    nb.method,
                )
                break

    if "ifsc" not in found:  # an IFSC is recognisable without its label
        for line in ex.lines:
            m = re.search(r"\b[A-Z]{4}[0O][A-Z0-9]{6}\b", line.text)
            if m and (v := n.normalise_ifsc(m[0])):
                found["ifsc"] = Field(
                    "ifsc",
                    m[0],
                    v,
                    line.page,
                    line.box,
                    line.confidence * FALLBACK_PENALTY,
                    f"{line.method}_fallback",
                )
                break
    if ex.qr_tokens:
        found["qr_token"] = Field(
            "qr_token", ex.qr_tokens[0], ex.qr_tokens[0], None, None, 1.0, "qr"
        )
    return list(found.values())


def needs_correction(field: Field, threshold: float) -> bool:
    return field.name in CRITICAL and field.confidence < threshold

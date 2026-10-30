"""Normalisers for amounts, amount in words, dates, IFSC, numbers and names. Pure functions."""

import re
from dataclasses import dataclass
from datetime import date, datetime

IFSC_RE = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

# ---------- amounts (paise) ----------

_AMOUNT_RE = re.compile(r"(\d[\d,\s]*)(?:\.(\d{1,2}))?")
_CURRENCY_RE = re.compile(r"(?i)\b(?:rs|inr|rupees)\b\.?|₹|/-|\bonly\b")


def amount_to_paise(text: str) -> int | None:
    """'Rs. 15,00,000.00/-' -> 150000000. Indian or western grouping both fine."""
    cleaned = _CURRENCY_RE.sub(" ", text)
    m = _AMOUNT_RE.search(cleaned)
    if not m:
        return None
    rupees = re.sub(r"[,\s]", "", m.group(1))
    paise = (m.group(2) or "0").ljust(2, "0")
    return int(rupees) * 100 + int(paise)


_UNITS = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen".split()
    )
}
_TENS = {
    w: (i + 2) * 10
    for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())
}
_SCALES = {
    "thousand": 1_000,
    "lakh": 100_000,
    "lac": 100_000,
    "lakhs": 100_000,
    "lacs": 100_000,
    "crore": 10_000_000,
    "crores": 10_000_000,
    "million": 1_000_000,
}


def _words_to_int(words: list[str]) -> int | None:
    total, current, seen = 0, 0, False
    for w in words:
        if w in _UNITS:
            current += _UNITS[w]
        elif w in _TENS:
            current += _TENS[w]
        elif w == "hundred":
            current = max(current, 1) * 100
        elif w in _SCALES:
            total += max(current, 1) * _SCALES[w]
            current = 0
        else:
            return None
        seen = True
    return total + current if seen else None


def words_to_paise(text: str) -> int | None:
    """'Rupees Fifteen Lakh and Fifty Paise Only' -> 150000050."""
    t = re.sub(r"[^a-z\s]", " ", text.lower().replace("-", " "))
    tokens = [w for w in t.split() if w not in {"rupees", "rupee", "rs", "inr", "only", "and"}]
    paise = 0
    if "paise" in tokens:
        i = j = tokens.index("paise")
        while j > 0 and i - j < 2 and (tokens[j - 1] in _UNITS or tokens[j - 1] in _TENS):
            j -= 1
        paise = _words_to_int(tokens[j:i]) or 0
        tokens = tokens[:j] + tokens[i + 1 :]
    if not tokens:
        return paise or None
    rupees = _words_to_int(tokens)
    return None if rupees is None else rupees * 100 + paise


# ---------- dates ----------


@dataclass(frozen=True)
class ParsedDate:
    value: date
    ambiguous: bool  # numeric day/month both <= 12 and different, e.g. 03/04/2026
    swapped: date | None  # the other reading when ambiguous


_NUMERIC_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
_ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_TEXT_FORMATS = (
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b, %Y",
    "%d %B, %Y",
)
_TEXT_DATE = re.compile(
    r"\b\d{1,2}[\s-][A-Za-z]{3,9},?[\s-]\d{4}\b|\b[A-Za-z]{3,9} \d{1,2}, \d{4}\b"
)


def parse_date(text: str) -> ParsedDate | None:
    """Explicit formats only. Numeric dates read day-first (Indian usage) and flag ambiguity."""
    if m := _ISO_DATE.search(text):
        try:
            return ParsedDate(date(int(m[1]), int(m[2]), int(m[3])), False, None)
        except ValueError:
            return None
    if m := _NUMERIC_DATE.search(text):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        try:
            value = date(y, mo, d)
        except ValueError:
            return None
        ambiguous = d <= 12 and mo <= 12 and d != mo
        swapped = date(y, d, mo) if ambiguous else None
        return ParsedDate(value, ambiguous, swapped)
    if m := _TEXT_DATE.search(text):
        raw = re.sub(r"\s+", " ", m[0]).strip()
        for fmt in _TEXT_FORMATS:
            try:
                return ParsedDate(datetime.strptime(raw, fmt).date(), False, None)
            except ValueError:
                continue
    return None


def add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 Feb into a non-leap year
        return d.replace(year=d.year + years, day=28)


# ---------- identifiers ----------


def normalise_ifsc(text: str) -> str | None:
    v = re.sub(r"[^A-Za-z0-9]", "", text).upper()
    if len(v) == 11 and v[4] == "O":  # common OCR slip: letter O for the fixed zero
        v = v[:4] + "0" + v[5:]
    return v if IFSC_RE.match(v) else None


def normalise_number(text: str | None) -> str | None:
    """Instrument numbers compare after removing commas, spaces, hyphens, slashes, leading zeros."""
    if not text:
        return None
    v = re.sub(r"[\s,\-/.]", "", text).upper().lstrip("0")
    return v or None


def normalise_rate(text: str) -> str | None:
    m = re.search(r"(\d{1,2})(?:\.(\d{1,2}))?\s*%?", text)
    if not m:
        return None
    return f"{int(m[1])}.{(m[2] or '0').ljust(2, '0')}"


def normalise_name(text: str) -> str:
    """Case, punctuation and '&' only. Trust, society, company and place words are kept."""
    t = text.lower().replace("&", " and ")
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def bank_key(ifsc: str | None, bank: str | None) -> str | None:
    """Bank code for the structured duplicate key: IFSC prefix, else the normalised name."""
    if ifsc and IFSC_RE.match(ifsc):
        return ifsc[:4]
    return normalise_name(bank) if bank else None


def split_holders(text: str) -> list[str]:
    return [p.strip(" .") for p in re.split(r"[,;\n]", text) if p.strip(" .")]

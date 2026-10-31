"""Sealed certificate body, amount in words, maturity value and the printable PDF with QR."""

import io
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pymupdf
import segno

from simbank.config import BANNER

QR_PREFIX = "FDRSEAL1"

_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _below_100(n: int) -> str:
    return _ONES[n] if n < 20 else _TENS[n // 10] + ("" if n % 10 == 0 else f" {_ONES[n % 10]}")


def _below_1000(n: int) -> str:
    head = f"{_ONES[n // 100]} hundred" if n >= 100 else ""
    tail = _below_100(n % 100) if n % 100 else ""
    return " ".join(p for p in (head, tail) if p)


def _int_words(n: int) -> str:
    if n >= 10_000_000:
        rest = n % 10_000_000
        return f"{_int_words(n // 10_000_000)} crore" + (f" {_int_words(rest)}" if rest else "")
    for size, name in ((100_000, "lakh"), (1000, "thousand")):
        if n >= size:
            rest = n % size
            return f"{_below_100(n // size)} {name}" + (f" {_int_words(rest)}" if rest else "")
    return _below_1000(n)


def rupees_in_words(paise: int) -> str:
    """Indian system: crore, lakh, thousand. 150000050 -> 'Fifteen Lakh and Fifty Paise'."""
    rupees, p = divmod(paise, 100)
    words = _int_words(rupees) if rupees else "zero"
    if p:
        words += f" and {_below_100(p)} paise"
    return words.title().replace(" And ", " and ")


def indian_grouping(paise: int) -> str:
    rupees, p = divmod(paise, 100)
    s = str(rupees)
    head, tail = s[:-3], s[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail]) + f".{p:02d}"


def maturity_value(principal: int, rate: str, issue: date, maturity: date) -> int:
    """Quarterly compounding, the usual bank convention for cumulative term deposits."""
    years = Decimal((maturity - issue).days) / Decimal(365)
    factor = (1 + Decimal(rate) / 400) ** (4 * years)
    return int((Decimal(principal) * factor).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def qr_token(bank_id: str, cert_id: str, digest: str) -> str:
    return f"{QR_PREFIX}|{bank_id}|{cert_id}|{digest}"


def _d(value: str) -> str:
    return date.fromisoformat(value).strftime("%d %b %Y")


def render_pdf(cert: dict[str, Any], token: str, branch: str, ifsc: str, payout: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (140, 430),
        "SYNTHETIC TEST DATA",
        fontsize=40,
        color=(0.88, 0.88, 0.88),
        morph=(pymupdf.Point(297, 421), pymupdf.Matrix(35)),
    )
    page.insert_text((50, 50), f"SIMBANK - {BANNER}", fontsize=13, color=(0.7, 0, 0))
    page.insert_text((50, 80), "Fixed Deposit Advice", fontsize=16)
    lien = cert["lien"]
    rows = [
        ("Certificate ID", cert["cert_id"]),
        ("Bank", "SimBank (Simulated)"),
        ("Branch", branch),
        ("IFSC", ifsc),
        ("FDR No", cert["fd_number"]),
        ("Depositor Names", ", ".join(cert["holder_names"])),
        ("Principal Amount", f"Rs. {indian_grouping(cert['principal'])}/-"),
        ("Amount in Words", f"Rupees {rupees_in_words(cert['principal'])} Only"),
        ("Rate of Interest", f"{cert['rate']}% p.a."),
        ("Date of Issue", _d(cert["issue_date"])),
        ("Date of Maturity", _d(cert["maturity_date"])),
        ("Maturity Value", f"Rs. {indian_grouping(cert['maturity_value'])}/-"),
        ("Interest Payout", payout.title()),
        ("Lien in favour of", lien["beneficiary"]),
        ("Lien Amount", f"Rs. {indian_grouping(lien['amount'])}/-"),
    ]
    y = 120
    for label, value in rows:
        page.insert_text((50, y), f"{label}: {value}", fontsize=11)
        y += 22
    terms = [
        "The deposit is held under lien in favour of the beneficiary named above.",
        "It is payable on demand to the beneficiary, without the depositor's consent.",
        "No loan, overdraft or other facility is allowed against this deposit.",
        "No set-off against other liabilities of the depositor.",
        "Release only on the written instruction of the beneficiary.",
    ]
    y += 10
    for t in terms:
        page.insert_text((50, y), t, fontsize=9)
        y += 14
    page.insert_text(
        (50, 800),
        "Issued by a bank simulator. Not a real bank instrument.",
        fontsize=8,
        color=(0.4, 0.4, 0.4),
    )
    buf = io.BytesIO()
    segno.make(token, error="m").save(buf, kind="png", scale=6, border=2)
    page.insert_image(pymupdf.Rect(430, 70, 550, 190), stream=buf.getvalue())
    data: bytes = doc.tobytes(garbage=3, deflate=True)
    return data

"""Bank letters for the letter checker demo: good, weak, conditional or contradictory.
Every letter is printed with the SIMULATED banner and SYNTHETIC TEST DATA."""

from typing import Literal

import pymupdf

from simbank.certificate import indian_grouping
from simbank.config import BANNER
from simbank.db import FD

Quality = Literal["good", "weak", "conditional", "contradictory"]


def sentences(fd: FD, quality: Quality) -> list[str]:
    amount = f"Rs. {indian_grouping(fd.lien_amount)}/-"
    clauses = {
        "identity": (
            f"We confirm that Fixed Deposit No. {fd.fd_number} for {amount} in the names of "
            f"{', '.join(fd.holder_names)} is held in favour of AICTE."
        ),
        "lien": f"A lien for {amount} has been marked in our records in favour of AICTE.",
        "demand": "The deposit is payable on demand to AICTE without reference to the depositor.",
        "clearance": "No other clearance is required for premature encashment by AICTE.",
        "facility": "No loan, overdraft or other facility will be granted against the deposit.",
        "verified": "The deposit has been verified from our branch records and is genuine.",
        "set_off": "There is no right of set-off against other liabilities of the depositor.",
        "release": "The deposit will be released only on the written instruction of AICTE.",
    }
    if quality == "weak":
        del clauses["set_off"], clauses["verified"]
    elif quality == "conditional":
        clauses["demand"] = (
            "The deposit is payable on demand to AICTE, subject to dues payable to the bank."
        )
        del clauses["set_off"]
    elif quality == "contradictory":
        clauses["facility_back"] = (
            "However, an overdraft may be granted to the depositor against the deposit on request."
        )
    return list(clauses.values())


def render(fd: FD, quality: Quality) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (120, 470),
        "SYNTHETIC TEST DATA",
        fontsize=40,
        color=(0.88, 0.88, 0.88),
        morph=(pymupdf.Point(297, 421), pymupdf.Matrix(35)),
    )
    page.insert_text((50, 50), f"SIMBANK - {BANNER}", fontsize=13, color=(0.7, 0, 0))
    page.insert_text((50, 80), "Lien Confirmation Letter", fontsize=16)
    page.insert_text((50, 110), f"Branch: {fd.branch}   IFSC: {fd.ifsc}", fontsize=10)
    page.insert_text((50, 130), "To: The Member Secretary, AICTE", fontsize=10)
    rect = pymupdf.Rect(50, 160, 545, 700)
    page.insert_textbox(rect, " ".join(sentences(fd, quality)), fontsize=11, lineheight=1.4)
    page.insert_text((50, 740), "Branch Manager, SimBank (simulated)", fontsize=10)
    data: bytes = doc.tobytes()
    return data

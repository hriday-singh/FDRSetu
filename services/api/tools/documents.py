"""Synthetic deposit documents in three fictional layouts, with scan noise.

`uv run python -m tools.documents --out ../../data/synthetic --count 20` (from services/api)
writes PDFs and PNG scans plus manifest.json with the ground-truth fields. Every document says
SYNTHETIC TEST DATA and uses a fictional bank, so nothing can pass as a real instrument."""

import argparse
import json
import random
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np
import pymupdf

Layout = Literal["advice", "receipt", "tabular"]
Noise = Literal["clean", "blur", "skew", "stamp", "perspective"]
WATERMARK = "SYNTHETIC TEST DATA"


@dataclass(frozen=True)
class Truth:
    layout: str
    number: str
    holders: list[str]
    principal: int  # paise
    issue_date: str
    maturity_date: str
    rate: str
    lien_beneficiary: str
    lien_amount: int


def _rs(paise: int) -> str:
    s = str(paise // 100)
    head, tail = s[:-3], s[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return "Rs. " + ",".join([*groups, tail]) + "/-"


def _d(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d %b %Y")


def truth(rng: random.Random, layout: Layout, i: int) -> Truth:
    issue = date(2020, 1, 1) + timedelta(days=rng.randrange(0, 2000))
    principal = rng.choice([5, 15, 35, 50, 70, 100]) * 100_000 * 100
    return Truth(
        layout=layout,
        number=f"FX{rng.randrange(10**9):09d}",
        holders=[f"Synthetic Trust No. {i}", "AICTE"],
        principal=principal,
        issue_date=issue.isoformat(),
        maturity_date=issue.replace(year=issue.year + 10).isoformat(),
        rate=rng.choice(["6.50", "7.00", "7.25"]),
        lien_beneficiary="AICTE",
        lien_amount=principal,
    )


def render(t: Truth) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (120, 470),
        WATERMARK,
        fontsize=40,
        color=(0.88, 0.88, 0.88),
        morph=(pymupdf.Point(297, 421), pymupdf.Matrix(35)),
    )
    bank = "Fictional Bank of Testing (synthetic)"
    rows = {
        "FDR No": t.number,
        "Depositor Names": ", ".join(t.holders),
        "Principal Amount": _rs(t.principal),
        "Rate of Interest": f"{t.rate}% p.a.",
        "Date of Issue": _d(t.issue_date),
        "Date of Maturity": _d(t.maturity_date),
        "Lien in favour of": t.lien_beneficiary,
        "Lien Amount": _rs(t.lien_amount),
    }
    if t.layout == "receipt":
        page.insert_text((50, 50), f"{bank} - Online Payment Receipt", fontsize=14)
        rows = {
            "Transaction No": t.number,
            "Paid by": t.holders[0],
            "Amount": _rs(t.principal),
            "Date of Payment": _d(t.issue_date),
            "Beneficiary": "AICTE",
        }
    else:
        title = "Term Deposit Advice" if t.layout == "advice" else "Fixed Deposit Receipt"
        page.insert_text((50, 50), f"{bank} - {title}", fontsize=14)
    y = 100.0
    for label, value in rows.items():
        if t.layout == "tabular":
            page.draw_rect(pymupdf.Rect(45, y - 14, 545, y + 6), color=(0.4, 0.4, 0.4), width=0.5)
            page.insert_text((50, y), label, fontsize=10)
            page.insert_text((250, y), value, fontsize=10)
        else:
            page.insert_text((50, y), f"{label}: {value}", fontsize=11)
        y += 22
    data: bytes = doc.tobytes()
    return data


def scan(pdf: bytes, noise: Noise, rng: random.Random) -> bytes:
    """Rasterise to PNG with one kind of scan noise."""
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        pix = doc[0].get_pixmap(dpi=200, alpha=False)
    img: Any = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3).copy()
    h, w = img.shape[:2]
    if noise == "blur":
        img = cv2.GaussianBlur(img, (5, 5), 1.2)
    elif noise == "skew":
        m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-4, 4), 1.0)
        img = cv2.warpAffine(img, m, (w, h), borderValue=(255, 255, 255))
    elif noise == "stamp":
        centre = (int(w * rng.uniform(0.4, 0.7)), int(h * rng.uniform(0.15, 0.35)))
        cv2.circle(img, centre, 140, (180, 60, 60), 6)
        cv2.putText(img, "SYNTHETIC", (centre[0] - 120, centre[1] + 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, (180, 60, 60), 4)  # fmt: skip
    elif noise == "perspective":
        d = int(w * 0.04)
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        dst = np.float32([[d, d], [w - d // 2, 0], [w, h - d], [0, h]])
        img = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, dst), (w, h),
                                  borderValue=(255, 255, 255))  # fmt: skip
    ok, png = cv2.imencode(".png", img)
    assert ok
    return bytes(png.tobytes())


def generate(out: Path, count: int, seed: int = 26265) -> list[dict[str, Any]]:
    rng = random.Random(seed)  # noqa: S311 - test data
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    layouts: list[Layout] = ["advice", "receipt", "tabular"]
    noises: list[Noise] = ["clean", "blur", "skew", "stamp", "perspective"]
    for i in range(count):
        t = truth(rng, layouts[i % 3], i)
        pdf = render(t)
        noise = noises[i % len(noises)]
        name = f"{i:03d}-{t.layout}-{noise}"
        (out / f"{name}.pdf").write_bytes(pdf)
        if noise != "clean":
            (out / f"{name}.png").write_bytes(scan(pdf, noise, rng))
        manifest.append({"file": name, "noise": noise, "truth": asdict(t)})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("../../data/synthetic/documents"))
    parser.add_argument("--count", type=int, default=30)
    parser.add_argument("--seed", type=int, default=26265)
    args = parser.parse_args()
    manifest = generate(args.out, args.count, args.seed)
    print(f"wrote {len(manifest)} synthetic documents to {args.out}")


if __name__ == "__main__":
    main()

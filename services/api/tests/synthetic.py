"""Synthetic fixtures: a signed certificate in SimBank's format, a printable advice PDF with its
QR, and a fake bank served through httpx.MockTransport. All watermarked SYNTHETIC TEST DATA."""

import io
import json
import uuid
from datetime import date
from typing import Any

import httpx
import pymupdf
import segno

from sealing import Ed25519PrivateKey, public_key_to_b64, seal_digest, sign

BANK_KEY = Ed25519PrivateKey.generate()
BANK_KEY_ID = "simbank-test"
BANK_PUBLIC = public_key_to_b64(BANK_KEY.public_key())
LAKH = 100_000 * 100


def certificate(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "cert_id": uuid.uuid4().hex,
        "bank_id": "SIMBANK",
        "notice": "SIMULATED BANK for demonstration",
        "fd_number": "SB0000012345",
        "holder_names": ["Alpha Educational Trust", "AICTE"],
        "principal": 35 * LAKH,
        "rate": "7.00",
        "issue_date": "2024-07-01",
        "maturity_date": "2034-07-01",
        "maturity_value": 7_000_000 * 100,
        "lien": {"beneficiary": "AICTE", "amount": 35 * LAKH, "payable_on_demand": True},
        "issued_at": "2024-07-01T10:00:00+00:00",
    }
    body.update(over)
    return sign(body, BANK_KEY, BANK_KEY_ID)


def token(cert: dict[str, Any]) -> str:
    return f"FDRSEAL1|{cert['bank_id']}|{cert['cert_id']}|{seal_digest(cert)}"


def _rs(paise: int) -> str:
    rupees = paise // 100
    s = str(rupees)
    head, tail = s[:-3], s[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "Rs. " + ",".join([*([head] if head else []), *groups, tail]) + ".00/-"


def advice_pdf(
    cert: dict[str, Any], qr: str | None = None, words: str | None = None, **printed: str
) -> bytes:
    """Print the certificate like SimBank does. `printed` overrides a printed value (tampering)."""

    def d(v: str) -> str:
        return date.fromisoformat(v).strftime("%d %b %Y")

    rows = {
        "Bank": "SimBank (Simulated)",
        "Branch": "Demo Branch",
        "IFSC": "SIMB0123456",
        "FDR No": cert["fd_number"],
        "Depositor Names": ", ".join(cert["holder_names"]),
        "Principal Amount": _rs(cert["principal"]),
        "Amount in Words": words or "Rupees Thirty Five Lakh Only",
        "Rate of Interest": f"{cert['rate']}% p.a.",
        "Date of Issue": d(cert["issue_date"]),
        "Date of Maturity": d(cert["maturity_date"]),
        "Maturity Value": _rs(cert["maturity_value"]),
        "Interest Payout": "Cumulative",
        "Lien in favour of": cert["lien"]["beneficiary"],
        "Lien Amount": _rs(cert["lien"]["amount"]),
    }
    rows.update(printed)
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (140, 430),
        "SYNTHETIC TEST DATA",
        fontsize=40,
        color=(0.88, 0.88, 0.88),
        morph=(pymupdf.Point(297, 421), pymupdf.Matrix(35)),
    )
    page.insert_text((50, 50), "SIMBANK - SIMULATED BANK for demonstration", fontsize=13)
    page.insert_text((50, 80), "Fixed Deposit Advice", fontsize=16)
    y = 120
    for label, value in rows.items():
        page.insert_text((50, y), f"{label}: {value}", fontsize=11)
        y += 22
    page.insert_text(
        (50, y + 10),
        "No loan, overdraft or other facility is allowed against this deposit.",
        fontsize=9,
    )
    if qr:
        buf = io.BytesIO()
        segno.make(qr, error="m").save(buf, kind="png", scale=6, border=2)
        page.insert_image(pymupdf.Rect(430, 70, 550, 190), stream=buf.getvalue())
    data: bytes = doc.tobytes()
    return data


def as_scan(pdf: bytes, rotate: float = 0.0) -> bytes:
    """Rasterise to a PNG (no text layer), optionally slightly rotated like a skewed scan."""
    import cv2
    import numpy as np

    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        pix = doc[0].get_pixmap(dpi=200, alpha=False)
    img: Any = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    if rotate:
        h, w = img.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), rotate, 1.0)
        img = cv2.warpAffine(img, m, (w, h), borderValue=(255, 255, 255))
    ok, png = cv2.imencode(".png", img)
    assert ok
    return bytes(png.tobytes())


class FakeBank:
    """Serves sealed certificates (GET /certificate/{id}) and signed FD status
    (GET /fd/{n}/status) like SimBank. `release` handles POST /release when set."""

    def __init__(self) -> None:
        self.certs: dict[str, dict[str, Any]] = {}
        self.status: dict[str, dict[str, Any]] = {}
        self.release: Any = None  # callable(instruction) -> (http status, body)

    def add(self, cert: dict[str, Any]) -> dict[str, Any]:
        self.certs[cert["cert_id"]] = cert
        self.status[cert["fd_number"]] = {
            "active": True,
            "closed": False,
            "lien_active": True,
            "facility_taken": False,
        }
        return cert

    def signed_status(self, fd_number: str) -> dict[str, Any]:
        body = {
            "bank_id": "SIMBANK",
            "fd_number": fd_number,
            "as_of": "2026-10-31T09:00:00+00:00",
            **self.status[fd_number],
        }
        return sign(body, BANK_KEY, BANK_KEY_ID)

    def client(self) -> httpx.Client:
        def handle(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            if path == "/release" and self.release is not None:
                code, body = self.release(json.loads(request.content))
                return httpx.Response(code, json=body)
            if path.startswith("/fd/") and path.endswith("/status"):
                fd_number = path.split("/")[2]
                if fd_number in self.status:
                    return httpx.Response(200, json=self.signed_status(fd_number))
            cert_id = path.rsplit("/", 1)[-1]
            if path.startswith("/certificate/") and cert_id in self.certs:
                return httpx.Response(200, json=self.certs[cert_id])
            return httpx.Response(404, json={"detail": "not found"})

        return httpx.Client(base_url="http://simbank.test", transport=httpx.MockTransport(handle))


def text_pdf(lines: list[str], title: str = "Bank Letter") -> bytes:
    """A text-layer PDF, one line per entry, watermarked like every synthetic document."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 40), "SYNTHETIC TEST DATA", fontsize=9, color=(0.6, 0.6, 0.6))
    page.insert_text((50, 70), title, fontsize=14)
    y = 100
    for line in lines:
        page.insert_text((50, y), line, fontsize=10)
        y += 18
    data: bytes = doc.tobytes()
    return data

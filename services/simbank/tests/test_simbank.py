from datetime import date

import numpy as np
import pymupdf
import pytest
import zxingcpp
from fastapi.testclient import TestClient

from sealing import BadSignature, public_key_from_b64, seal_digest, verify
from simbank.certificate import indian_grouping, maturity_value, rupees_in_words

FD = {
    "holder_names": ["Alpha Educational Trust", "AICTE"],
    "principal": 1_500_000 * 100,
    "rate": "7.00",
    "issue_date": "2024-07-01",
    "maturity_date": "2034-07-01",
}


def _trusted(client: TestClient) -> dict[str, object]:
    pk = client.get("/public-key").json()
    return {pk["key_id"]: public_key_from_b64(pk["public_key"])}


def test_create_fd_returns_verifiable_sealed_certificate(client: TestClient) -> None:
    r = client.post("/fd", json=FD)
    assert r.status_code == 201
    assert r.headers["X-Simulated-Bank"] == "SIMULATED BANK for demonstration"
    cert = r.json()["certificate"]
    payload = verify(cert, _trusted(client))  # type: ignore[arg-type]
    assert payload["principal"] == FD["principal"] and payload["lien"]["beneficiary"] == "AICTE"
    assert payload["lien"]["amount"] == FD["principal"]
    assert r.json()["qr_token"].endswith(seal_digest(cert))

    fetched = client.get(f"/certificate/{cert['cert_id']}").json()
    assert fetched == cert

    tampered = {**cert, "principal": cert["principal"] + 100}
    with pytest.raises(BadSignature):
        verify(tampered, _trusted(client))  # type: ignore[arg-type]


def test_pdf_has_text_and_qr(client: TestClient) -> None:
    created = client.post("/fd", json=FD).json()
    pdf = client.get(created["pdf_url"]).content
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        text = doc[0].get_text()
        pix = doc[0].get_pixmap(dpi=150)
    assert created["certificate"]["fd_number"] in text
    assert "15,00,000.00" in text and "Fifteen Lakh" in text
    assert "SIMULATED BANK" in text and "SYNTHETIC TEST DATA" in text
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    assert [b.text for b in zxingcpp.read_barcodes(img)] == [created["qr_token"]]


def test_signed_status(client: TestClient) -> None:
    fd_number = client.post("/fd", json=FD).json()["certificate"]["fd_number"]
    status = client.get(f"/fd/{fd_number}/status").json()
    payload = verify(status, _trusted(client))  # type: ignore[arg-type]
    assert payload["active"] and payload["lien_active"] and not payload["facility_taken"]
    assert client.get("/fd/NOPE/status").status_code == 404


def test_rejects_bad_dates(client: TestClient) -> None:
    assert client.post("/fd", json={**FD, "maturity_date": "2020-01-01"}).status_code == 422


def test_words_grouping_and_maturity() -> None:
    assert rupees_in_words(150000050) == "Fifteen Lakh and Fifty Paise"
    assert rupees_in_words(1_23_45_678_00) == (
        "One Crore Twenty Three Lakh Forty Five Thousand Six Hundred Seventy Eight"
    )
    assert indian_grouping(1_23_45_678_00) == "1,23,45,678.00"
    assert indian_grouping(500_00) == "500.00"
    # 10 years at 7% quarterly is just over 2x.
    mv = maturity_value(100_000_00, "7.00", date(2024, 7, 1), date(2034, 7, 1))
    assert 200_00_000 < mv < 201_00_000

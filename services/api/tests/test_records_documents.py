import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CheckResult, Job
from tests.conftest import LAKH, auth, fdr_body


def _pdf(text: str = "Term Deposit Advice") -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    data: bytes = doc.tobytes()
    return data


def test_institution_user_is_scoped(client: TestClient, seed: dict[str, int]) -> None:
    a, b = auth(client, "inst_user_a"), auth(client, "inst_user_b")
    created = client.post("/api/v1/instruments", json=fdr_body(), headers=a)
    assert created.status_code == 201, created.text
    iid = created.json()["id"]
    assert created.json()["institution_id"] == seed["inst_a"]

    assert client.get(f"/api/v1/instruments/{iid}", headers=b).status_code == 404
    assert client.get("/api/v1/instruments", headers=b).json()["total"] == 0
    listing = client.get("/api/v1/instruments", headers=auth(client, "scrutiny")).json()
    assert listing["total"] == 1 and listing["limit"] == 50 and listing["offset"] == 0
    assert client.get("/api/v1/institutions", headers=b).json()["total"] == 1


def test_instrument_validation_by_route(client: TestClient, seed: dict[str, int]) -> None:
    a = auth(client, "inst_user_a")
    no_maturity = fdr_body(maturity_date=None)
    assert client.post("/api/v1/instruments", json=no_maturity, headers=a).status_code == 422
    online = {
        "route": "online_payment",
        "number": "UTR123456",
        "issue_date": "2025-06-01",
        "principal": 35 * LAKH,
        "bank": "Synthetic Bank",
    }
    assert client.post("/api/v1/instruments", json=online, headers=a).status_code == 201
    # A legacy FDR without a number is still accepted.
    assert (
        client.post("/api/v1/instruments", json=fdr_body(number=None), headers=a).status_code == 201
    )


def test_filters_and_roles(client: TestClient, seed: dict[str, int]) -> None:
    a = auth(client, "inst_user_a")
    client.post("/api/v1/instruments", json=fdr_body(), headers=a)
    client.post("/api/v1/instruments", json=fdr_body(principal=5 * LAKH, number="X9"), headers=a)
    s = auth(client, "scrutiny")
    r = client.get("/api/v1/instruments", params={"min_principal": 10 * LAKH}, headers=s).json()
    assert r["total"] == 1
    r = client.get("/api/v1/instruments", params={"number": "fd 000123"}, headers=s).json()
    assert r["total"] == 1
    assert (
        client.post(
            "/api/v1/instruments", json=fdr_body(), headers=auth(client, "auditor")
        ).status_code
        == 403
    )


def test_renewal_chain(client: TestClient, seed: dict[str, int]) -> None:
    a = auth(client, "inst_user_a")
    parent = client.post("/api/v1/instruments", json=fdr_body(), headers=a).json()["id"]
    child = client.post(
        f"/api/v1/instruments/{parent}/renewal",
        json={
            **fdr_body(number="FD-000999", issue_date="2034-07-01", maturity_date="2044-07-01"),
            "reason": "Renewed on maturity",
        },
        headers=a,
    )
    assert child.status_code == 201, child.text
    chain = client.get(f"/api/v1/instruments/{child.json()['id']}/chain", headers=a).json()
    assert [c["id"] for c in chain] == [parent, child.json()["id"]]


def test_upload_dedup_download_and_page(
    client: TestClient, session: Session, seed: dict[str, int]
) -> None:
    a = auth(client, "inst_user_a")
    iid = client.post("/api/v1/instruments", json=fdr_body(), headers=a).json()["id"]
    form = {"owner_type": "instrument", "owner_id": str(iid), "kind": "fdr_advice"}
    pdf = _pdf()
    first = client.post("/api/v1/documents", data=form, files={"file": ("a.pdf", pdf)}, headers=a)
    assert first.status_code == 201, first.text
    doc = first.json()["document"]
    assert doc["pages"] == 1 and doc["content_type"] == "application/pdf"

    second = client.post(
        "/api/v1/documents", data=form, files={"file": ("b.pdf", pdf)}, headers=a
    ).json()
    assert second["duplicate_of"] == [doc["id"]]
    assert second["document"]["version"] == 2
    flags = session.scalars(select(CheckResult).where(CheckResult.rule_id == "duplicate_sha256"))
    assert len(list(flags)) == 1
    assert len(list(session.scalars(select(Job)))) == 2

    got = client.get(f"/api/v1/documents/{doc['id']}/file", headers=a)
    assert got.content == pdf
    png = client.get(f"/api/v1/documents/{doc['id']}/pages/1.png", headers=a)
    assert png.content.startswith(b"\x89PNG")
    assert (
        client.get(
            f"/api/v1/documents/{doc['id']}/file", headers=auth(client, "inst_user_b")
        ).status_code
        == 404
    )


def test_upload_rejects_bad_type_and_foreign_owner(
    client: TestClient, seed: dict[str, int]
) -> None:
    a = auth(client, "inst_user_a")
    iid = client.post("/api/v1/instruments", json=fdr_body(), headers=a).json()["id"]
    form = {"owner_type": "instrument", "owner_id": str(iid), "kind": "fdr_advice"}
    exe = client.post(
        "/api/v1/documents", data=form, files={"file": ("x.pdf", b"MZ\x90\x00")}, headers=a
    )
    assert exe.status_code == 415
    other = client.post(
        "/api/v1/documents",
        data=form,
        files={"file": ("a.pdf", _pdf())},
        headers=auth(client, "inst_user_b"),
    )
    assert other.status_code == 404

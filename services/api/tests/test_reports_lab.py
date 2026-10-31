"""Reports (CSV, PDF, scoping, formula injection) and the Test Lab runner on a tiny suite."""

import csv
import io
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.jobs.worker import drain
from app.services import lab, reports
from tests.conftest import auth, fdr_body


def test_reports_csv_pdf_and_scope(client: TestClient, seed: dict[str, int]) -> None:
    a = auth(client, "inst_user_a")
    client.post("/api/v1/instruments", json=fdr_body(bank="=HYPERLINK(1)"), headers=a)
    r = client.get("/api/v1/reports/instruments", headers=auth(client, "scrutiny"))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[0][0] == "id" and len(rows) == 2
    assert rows[1][3] == "'=HYPERLINK(1)"  # never a live formula
    pdf = client.get(
        "/api/v1/reports/releases", params={"format": "pdf"}, headers=auth(client, "auditor")
    )
    with pymupdf.open(stream=pdf.content, filetype="pdf") as doc:
        assert "Release register" in doc[0].get_text()
    other = client.get("/api/v1/reports/instruments", headers=auth(client, "inst_user_b"))
    assert len(list(csv.reader(io.StringIO(other.content.decode("utf-8-sig"))))) == 1
    assert client.get("/api/v1/reports/nope", headers=a).status_code == 404
    assert reports._cell(None) == "" and reports._cell(5) == "5"


@pytest.fixture
def tiny_suite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_sealing.py").write_text(
        "def test_ok():\n    assert True\n\ndef test_bad():\n    assert 1 == 2\n"
    )
    monkeypatch.setattr(lab, "SUITES", [("sealing", tmp_path)])
    return tmp_path


def test_lab_run_reports_counts(client: TestClient, seed: dict[str, int], tiny_suite: Path) -> None:
    admin = auth(client, "admin")
    assert client.get("/api/v1/lab/results", headers=admin).status_code == 404
    r = client.post("/api/v1/lab/run", headers=admin)
    assert r.status_code == 202, r.text
    assert client.post("/api/v1/lab/run", headers=admin).status_code == 409  # one at a time
    assert client.post("/api/v1/lab/run", headers=auth(client, "scrutiny")).status_code == 403
    drain()
    res = client.get("/api/v1/lab/results", headers=auth(client, "auditor")).json()
    assert res["run"]["status"] == "done"
    assert (res["passed"], res["total"]) == (1, 2)
    (group,) = res["run"]["suites_json"]
    assert group["check"] == "Canonical JSON and Ed25519 signatures" and group["failed"] == 1
    assert "No real-world accuracy" in res["notice"]

"""Tests for Reports (CSV/PDF export, formula injection protection, scoping) and Test Lab."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models import LabRun
from app.models.enums import JobStatus
from app.services import lab, reports
from tests import synthetic as syn
from tests.conftest import auth, fdr_body, submit


def test_reports_export_csv_and_pdf(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))

    # Admin requests CSV reports
    r_inst = client.get("/api/v1/reports/instruments?format=csv", headers=auth(client, "admin"))
    assert r_inst.status_code == 200
    assert "text/csv" in r_inst.headers["content-type"]
    assert "SB0000012345" in r_inst.text

    # PDF format
    r_pdf = client.get("/api/v1/reports/instruments?format=pdf", headers=auth(client, "admin"))
    assert r_pdf.status_code == 200
    assert "application/pdf" in r_pdf.headers["content-type"]
    assert len(r_pdf.content) > 100

    # Other reports
    for rep in ["alerts", "matured_unclaimed", "releases"]:
        r = client.get(f"/api/v1/reports/{rep}?format=csv", headers=auth(client, "admin"))
        assert r.status_code == 200


def test_reports_formula_injection_defense() -> None:
    # Any cell beginning with =, +, -, @, \t, \r must be prefixed with a single quote
    assert reports._cell("=SUM(A1:A10)") == "'=SUM(A1:A10)"
    assert reports._cell("+12345") == "'+12345"
    assert reports._cell("-999") == "'-999"
    assert reports._cell("@EVIL") == "'@EVIL"
    assert reports._cell("Safe String") == "Safe String"


def test_reports_scoping(client: TestClient, bank: syn.FakeBank) -> None:
    cert = bank.add(syn.certificate())
    iid = submit(client, syn.advice_pdf(cert, qr=syn.token(cert)))

    # User from Institution B gets an empty register (or only their own data)
    r_b = client.get("/api/v1/reports/instruments?format=csv", headers=auth(client, "inst_user_b"))
    assert r_b.status_code == 200
    assert "SB0000012345" not in r_b.text

    # User from Institution A sees it
    r_a = client.get("/api/v1/reports/instruments?format=csv", headers=auth(client, "inst_user_a"))
    assert r_a.status_code == 200
    assert "SB0000012345" in r_a.text


def test_reports_not_found(client: TestClient, seed: dict[str, int]) -> None:
    r = client.get("/api/v1/reports/nonexistent?format=csv", headers=auth(client, "admin"))
    assert r.status_code == 404


def test_lab_parse_junit() -> None:
    sample_xml = """<testsuites>
        <testsuite name="pytest">
            <testcase classname="tests.test_amount" name="test_table_1_4" time="0.05" />
            <testcase classname="tests.test_amount" name="test_doubling" time="0.02">
                <failure message="assertion failed" />
            </testcase>
            <testcase classname="tests.test_amount" name="test_skipped" time="0.01">
                <skipped />
            </testcase>
        </testsuite>
    </testsuites>"""
    grouped = lab.parse_junit(sample_xml, "api")
    assert len(grouped) == 1
    g = grouped[0]
    assert g["suite"] == "api"
    assert g["module"] == "test_amount"
    assert g["passed"] == 1
    assert g["failed"] == 1
    assert g["skipped"] == 1
    assert g["total"] == 3


def test_lab_api_endpoints(client: TestClient, session: Any, seed: dict[str, int]) -> None:
    # Non-admin forbidden to run lab
    r_forbidden = client.post("/api/v1/lab/run", headers=auth(client, "inst_user_a"))
    assert r_forbidden.status_code == 403

    # Admin starts lab run
    r_run = client.post("/api/v1/lab/run", headers=auth(client, "admin"))
    assert r_run.status_code == 202
    data = r_run.json()
    run_id = data["id"]
    assert data["status"] == "queued"

    # Concurrency conflict
    r_conflict = client.post("/api/v1/lab/run", headers=auth(client, "admin"))
    assert r_conflict.status_code == 409

    # Mock completion of the run
    run_record = session.get(LabRun, run_id)
    assert run_record is not None
    run_record.status = JobStatus.DONE
    run_record.suites_json = [
        {"suite": "api", "module": "test_amount", "passed": 10, "failed": 0, "skipped": 0, "total": 10, "check": "Amount rules"}
    ]
    session.commit()

    # Query results
    r_res = client.get(f"/api/v1/lab/results?run_id={run_id}", headers=auth(client, "admin"))
    assert r_res.status_code == 200
    res_data = r_res.json()
    assert res_data["passed"] == 10
    assert res_data["total"] == 10
    assert "No real-world accuracy is claimed" in res_data["notice"]

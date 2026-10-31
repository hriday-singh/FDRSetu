import base64
import os
import secrets
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

# Settings are read at import time, so point everything at a throwaway folder first.
_TMP = Path(tempfile.mkdtemp(prefix="fdrsetu-test-"))
os.environ.update(
    {
        "DATABASE_URL": f"sqlite:///{(_TMP / 'test.db').as_posix()}",
        "VAULT_DIR": str(_TMP / "vault"),
        "VAULT_KEY": base64.b64encode(secrets.token_bytes(32)).decode(),
        "JWT_SECRET": secrets.token_urlsafe(48),
        "RATE_LIMIT_ENABLED": "false",
        "COOKIE_SECURE": "false",
        "AICTE_SIGNING_KEY_FILE": str(_TMP / "aicte.pem"),
        # SimBank is mounted inside the API; keep its files out of services/simbank too.
        "SIMBANK_DATABASE_URL": f"sqlite:///{(_TMP / 'simbank.db').as_posix()}",
        "SIMBANK_KEY_FILE": str(_TMP / "simbank.pem"),
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Institution, User  # noqa: E402
from app.models.enums import Role  # noqa: E402
from app.security import hash_password  # noqa: E402

if TYPE_CHECKING:
    from tests import synthetic as syn

PASSWORD = "correct horse battery"
_HASH = hash_password(PASSWORD)


@pytest.fixture(autouse=True)
def fresh_db() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def session() -> Iterator[Session]:
    with SessionLocal() as s:
        yield s


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def seed(session: Session) -> dict[str, int]:
    """Two institutions and one user per role. Returns ids by short name."""
    a = Institution(
        permanent_id="1-TEST-A",
        name="Alpha Institute of Technology",
        trust_name="Alpha Educational Trust",
    )
    b = Institution(permanent_id="1-TEST-B", name="Beta College", trust_name="Beta Society")
    session.add_all([a, b])
    session.flush()
    ids = {"inst_a": a.id, "inst_b": b.id}
    people = {
        "inst_user_a": (Role.INSTITUTION, a.id),
        "inst_user_b": (Role.INSTITUTION, b.id),
        "scrutiny": (Role.SCRUTINY, None),
        "approver": (Role.APPROVER, None),
        "admin": (Role.ADMIN, None),
        "auditor": (Role.AUDITOR, None),
        "pgrc": (Role.CLEARANCE, None),
        "vigilance": (Role.CLEARANCE, None),
        "grant_bureau": (Role.CLEARANCE, None),
        "bureau": (Role.APPROVAL_BUREAU, None),
        "council": (Role.COUNCIL, None),
    }
    for name, (role, inst) in people.items():
        u = User(
            name=name,
            email=f"{name}@test.local",
            role=role,
            unit=name if role == Role.CLEARANCE else None,
            institution_id=inst,
            password_hash=_HASH,
        )
        session.add(u)
        session.flush()
        ids[name] = u.id
    session.commit()
    return ids


def auth(client: TestClient, name: str) -> dict[str, str]:
    r = client.post(
        "/api/v1/auth/login", json={"email": f"{name}@test.local", "password": PASSWORD}
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


LAKH = 100_000 * 100  # paise


def fdr_body(**over: object) -> dict[str, object]:
    body: dict[str, object] = {
        "route": "legacy_fdr",
        "bank": "Synthetic Bank of Testing",
        "branch": "Main Branch",
        "ifsc": "SYNB0001234",
        "number": "FD-000123",
        "holders": ["Alpha Educational Trust", "AICTE"],
        "principal": 35 * LAKH,
        "issue_date": "2024-07-01",
        "maturity_date": "2034-07-01",
        "rate": "7.00",
        "lien_beneficiary": "AICTE",
        "lien_amount": 35 * LAKH,
    }
    body.update(over)
    return body


@pytest.fixture
def bank(client: TestClient, seed: dict[str, int]) -> Iterator["syn.FakeBank"]:
    """A fake SimBank whose key the admin has trusted."""
    from app.integrations import simbank
    from tests import synthetic as syn

    fake = syn.FakeBank()
    original = simbank.client_factory
    simbank.client_factory = fake.client
    r = client.post(
        "/api/v1/admin/trusted-keys",
        headers=auth(client, "admin"),
        json={"bank_id": "SIMBANK", "key_id": syn.BANK_KEY_ID, "public_key": syn.BANK_PUBLIC},
    )
    assert r.status_code == 201, r.text
    yield fake
    simbank.client_factory = original


def upload(
    client: TestClient, iid: int, data: bytes, kind: str, name: str = "doc.pdf", user: str = ""
) -> int:
    r = client.post(
        "/api/v1/documents",
        headers=auth(client, user or "inst_user_a"),
        files={"file": (name, data)},
        data={"owner_type": "instrument", "owner_id": str(iid), "kind": kind},
    )
    assert r.status_code == 201, r.text
    return int(r.json()["document"]["id"])


def submit(client: TestClient, data: bytes, name: str = "fdr.pdf", **over: Any) -> int:
    """Create a SimBank-style FDR record, upload its advice and run the worker to completion."""
    from app.jobs.worker import drain

    defaults: dict[str, Any] = {
        "number": "SB0000012345",
        "bank": "SimBank (Simulated)",
        "ifsc": "SIMB0123456",
        "branch": "Demo Branch",
        "maturity_value": 7_000_000 * 100,
    }
    body = fdr_body(**{**defaults, **over})
    r = client.post("/api/v1/instruments", json=body, headers=auth(client, "inst_user_a"))
    assert r.status_code == 201, r.text
    iid = int(r.json()["id"])
    upload(client, iid, data, "fdr_advice", name)
    drain()
    return iid

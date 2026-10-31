import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

_TMP = Path(tempfile.mkdtemp(prefix="simbank-test-"))
os.environ.update(
    {
        "SIMBANK_DATABASE_URL": f"sqlite:///{(_TMP / 'simbank.db').as_posix()}",
        "SIMBANK_KEY_FILE": str(_TMP / "simbank.pem"),
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from simbank.db import Base, engine  # noqa: E402
from simbank.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)

"""HTTP client for the simulated bank. Responses are untrusted until their signature verifies."""

from collections.abc import Callable
from typing import Any

import httpx

from app.config import get_settings


def _default_client() -> httpx.Client:
    return httpx.Client(base_url=get_settings().simbank_url, timeout=10.0)


# Tests swap this for a client bound to a fake bank.
client_factory: Callable[[], httpx.Client] = _default_client


def fetch_certificate(cert_id: str) -> dict[str, Any] | None:
    with client_factory() as client:
        r = client.get(f"/certificate/{cert_id}")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    body = r.json()
    return body if isinstance(body, dict) else None


def fetch_status(fd_number: str) -> dict[str, Any] | None:
    """Signed status of a simulated FD; the caller verifies the signature."""
    with client_factory() as client:
        r = client.get(f"/fd/{fd_number}/status")
    if r.status_code == 404:
        return None
    r.raise_for_status()
    body = r.json()
    return body if isinstance(body, dict) else None


def post_release(instruction: dict[str, Any]) -> dict[str, Any]:
    """Send a signed release instruction. SimBank answers with a signed acknowledgement or a
    signed refusal (HTTP 200 or 409); anything else is a transport error and is retried."""
    with client_factory() as client:
        r = client.post("/release", json=instruction)
    if r.status_code not in (200, 409):
        r.raise_for_status()
    body = r.json()
    if not isinstance(body, dict):
        raise ValueError("SimBank reply is not an object")
    return body

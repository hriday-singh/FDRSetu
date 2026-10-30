"""Canonical JSON and Ed25519 sign/verify, shared by FDR Setu and SimBank.

Both services import this so the bytes that get signed can never drift apart.
"""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

__all__ = [
    "BadSignature",
    "Ed25519PrivateKey",
    "Ed25519PublicKey",
    "SealError",
    "UnknownKey",
    "canonical",
    "load_or_create_private_key",
    "public_key_from_b64",
    "public_key_to_b64",
    "seal_digest",
    "sign",
    "verify",
]


class SealError(Exception):
    """Base for every signing or verification failure."""


class UnknownKey(SealError):
    pass


class BadSignature(SealError):
    pass


def _reject_floats(obj: Any) -> None:
    # Float formatting is not stable across languages, so signed objects carry
    # money as integer paise and rates as strings.
    if isinstance(obj, float):
        raise SealError("floats are not allowed in signed objects")
    if isinstance(obj, Mapping):
        for v in obj.values():
            _reject_floats(v)
    elif isinstance(obj, list | tuple):
        for v in obj:
            _reject_floats(v)


def canonical(obj: Mapping[str, Any]) -> bytes:
    _reject_floats(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sign(obj: Mapping[str, Any], private_key: Ed25519PrivateKey, key_id: str) -> dict[str, Any]:
    payload = {k: v for k, v in obj.items() if k != "signature"}
    payload["key_id"] = key_id
    signature = private_key.sign(canonical(payload))
    return {**payload, "signature": base64.b64encode(signature).decode()}


def verify(obj: Mapping[str, Any], trusted_keys: Mapping[str, Ed25519PublicKey]) -> dict[str, Any]:
    """Return the payload without its signature, or raise UnknownKey / BadSignature."""
    key_id = obj.get("key_id")
    if not isinstance(key_id, str) or key_id not in trusted_keys:
        raise UnknownKey(f"key_id {key_id!r} is not trusted")
    signature = obj.get("signature")
    if not isinstance(signature, str):
        raise BadSignature("signature missing")
    payload = {k: v for k, v in obj.items() if k != "signature"}
    try:
        trusted_keys[key_id].verify(base64.b64decode(signature, validate=True), canonical(payload))
    except (InvalidSignature, ValueError) as exc:
        raise BadSignature("signature does not verify") from exc
    return payload


def seal_digest(obj: Mapping[str, Any]) -> str:
    """Short digest of a signed object's signature, printed in the certificate QR."""
    return hashlib.sha256(str(obj["signature"]).encode()).hexdigest()[:16]


def public_key_to_b64(key: Ed25519PublicKey) -> str:
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(raw).decode()


def public_key_from_b64(value: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(base64.b64decode(value, validate=True))


def load_or_create_private_key(path: Path) -> Ed25519PrivateKey:
    """Load a PEM private key, creating one on first use. Keep the file outside the repo."""
    if path.exists():
        key = serialization.load_pem_private_key(path.read_bytes(), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise SealError(f"{path} is not an Ed25519 private key")
        return key
    key = Ed25519PrivateKey.generate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    path.chmod(0o600)
    return key

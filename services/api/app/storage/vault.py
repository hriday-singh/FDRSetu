"""Encrypted file vault. AES-256-GCM, random nonce per file, the file name bound in as AAD."""

import base64
import os
import uuid
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import get_settings


@lru_cache
def _aead() -> AESGCM:
    key = base64.b64decode(get_settings().vault_key or "", validate=True)
    if len(key) != 32:
        raise RuntimeError("VAULT_KEY must be 32 bytes, base64 encoded")
    return AESGCM(key)


def _path(name: str) -> Path:
    if not all(c.isalnum() or c in "-." for c in name):
        raise ValueError("bad vault name")
    return get_settings().vault_dir / name[:2] / name[2:4] / f"{name}.bin"


def put(data: bytes, name: str | None = None) -> str:
    name = name or str(uuid.uuid4())
    nonce = os.urandom(12)
    # AAD = name, so a file copied over another id fails to decrypt.
    blob = nonce + _aead().encrypt(nonce, data, name.encode())
    path = _path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(blob)
    tmp.replace(path)
    return name


def get(name: str) -> bytes:
    blob = _path(name).read_bytes()
    return _aead().decrypt(blob[:12], blob[12:], name.encode())


def exists(name: str) -> bool:
    return _path(name).exists()

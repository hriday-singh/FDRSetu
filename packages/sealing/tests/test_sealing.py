from pathlib import Path

import pytest

from sealing import (
    BadSignature,
    Ed25519PrivateKey,
    SealError,
    UnknownKey,
    canonical,
    load_or_create_private_key,
    public_key_from_b64,
    public_key_to_b64,
    seal_digest,
    sign,
    verify,
)

KEY = Ed25519PrivateKey.generate()
TRUSTED = {"k1": KEY.public_key()}
OBJ = {"fd_number": "SB001", "principal": 150000000, "rate": "7.00", "holders": ["Trust", "AICTE"]}


def test_canonical_is_sorted_compact_utf8() -> None:
    assert canonical({"b": 1, "a": "₹"}) == '{"a":"₹","b":1}'.encode()


def test_canonical_rejects_floats() -> None:
    with pytest.raises(SealError):
        canonical({"rate": 7.0})
    with pytest.raises(SealError):
        canonical({"nested": [{"x": 1.5}]})


def test_sign_then_verify_returns_payload() -> None:
    signed = sign(OBJ, KEY, "k1")
    payload = verify(signed, TRUSTED)
    assert payload == {**OBJ, "key_id": "k1"}


def test_edited_field_fails() -> None:
    signed = sign(OBJ, KEY, "k1")
    signed["principal"] = 150000001
    with pytest.raises(BadSignature):
        verify(signed, TRUSTED)


def test_unknown_key_fails() -> None:
    signed = sign(OBJ, KEY, "k2")
    with pytest.raises(UnknownKey):
        verify(signed, TRUSTED)


def test_wrong_key_fails() -> None:
    signed = sign(OBJ, Ed25519PrivateKey.generate(), "k1")
    with pytest.raises(BadSignature):
        verify(signed, TRUSTED)


def test_garbage_signature_fails() -> None:
    signed = {**sign(OBJ, KEY, "k1"), "signature": "not base64!!"}
    with pytest.raises(BadSignature):
        verify(signed, TRUSTED)


def test_resigning_replaces_old_signature() -> None:
    signed = sign(sign(OBJ, KEY, "k1"), KEY, "k1")
    assert verify(signed, TRUSTED)["fd_number"] == "SB001"


def test_public_key_roundtrip_and_digest() -> None:
    pub = public_key_from_b64(public_key_to_b64(KEY.public_key()))
    signed = sign(OBJ, KEY, "k1")
    verify(signed, {"k1": pub})
    assert len(seal_digest(signed)) == 16


def test_key_file_created_then_reloaded(tmp_path: Path) -> None:
    path = tmp_path / "keys" / "k.pem"
    first = load_or_create_private_key(path)
    second = load_or_create_private_key(path)
    assert public_key_to_b64(first.public_key()) == public_key_to_b64(second.public_key())

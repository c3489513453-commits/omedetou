import hashlib
import re

import pytest

from omedetou_admin.auth_crypto import hash_password, hash_token, new_opaque_token, verify_password


@pytest.mark.parametrize("password", ["a" * 10, "あ" * 128])
def test_password_boundaries_use_argon2id(password: str) -> None:
    encoded = hash_password(password)
    assert encoded.startswith("$argon2id$")
    assert password not in encoded
    assert verify_password(encoded, password)
    assert not verify_password(encoded, password + "wrong")
    assert hash_password(password) != encoded


@pytest.mark.parametrize("length", [0, 9, 129])
def test_password_outside_contract_is_rejected(length: int) -> None:
    with pytest.raises(ValueError):
        hash_password("a" * length)


@pytest.mark.parametrize("encoded", ["", "not-a-hash", "$argon2id$invalid", "$argon2i$invalid"])
def test_invalid_password_hash_fails_closed(encoded: str) -> None:
    assert not verify_password(encoded, "correct password")


def test_opaque_tokens_are_random_and_only_digest_is_persisted() -> None:
    raw, digest = new_opaque_token()
    other, other_digest = new_opaque_token()
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", raw)
    assert raw != other
    assert digest != other_digest
    assert re.fullmatch(r"[a-f0-9]{64}", digest)
    assert raw not in digest
    assert digest == hashlib.sha256(raw.encode("utf-8")).hexdigest()
    assert hash_token("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

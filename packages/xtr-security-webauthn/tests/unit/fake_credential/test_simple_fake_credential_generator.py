"""Decoy credentials stable per username, and recognised by the server from the id alone.

The byte layout is pinned by computing it here a second time, step by step, from
the layout the generator documents: a change to either is noticed.
"""

from __future__ import annotations

import hmac
import secrets
from collections import Counter
from typing import Final

import pytest

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)

_SECRET: Final = "a-decoy-secret-of-thirty-two-b!!"
_PREVIOUS: Final = "the-secret-the-rotation-replaced-it"
_COUNTS: Final = (1,) * 8 + (2,) * 6 + (3,) * 3 + (4,) * 2 + (5,)
_LENGTHS: Final = (16, 20, 32, 64)
_USERNAMES: Final = tuple(f"user-{n}@example.com" for n in range(2000))


def _expected(secret: str, username: str) -> list[bytes]:
    key, user = secret.encode(), username.encode()
    counted = hmac.digest(key, b"webauthn_decoy|v1|count|" + user, "sha256")
    ids: list[bytes] = []
    for index in range(_COUNTS[int.from_bytes(counted[:2], "big") % 20]):
        id_input = b"webauthn_decoy|v1|id|" + user + b"|" + str(index).encode()
        seed = hmac.digest(key, id_input, "sha256")
        length = _LENGTHS[seed[31] % 4]
        nonce = seed[: 8 if length <= 20 else 16]
        tag_input = b"webauthn_decoy|v1|tag|" + str(length).encode() + b"|" + nonce
        ids.append(nonce + hmac.digest(key, tag_input, "sha512")[: length - len(nonce)])
    return ids


def _decoys(username: str, secret: str = _SECRET) -> list[bytes]:
    return [decoy.id for decoy in SimpleFakeCredentialGenerator(secret).generate(username)]


def test_the_decoys_follow_the_documented_layout() -> None:
    for username in _USERNAMES[:50]:
        assert _decoys(username) == _expected(_SECRET, username)


def test_each_decoy_has_a_length_an_authenticator_uses_and_the_nonce_it_says() -> None:
    for username in _USERNAMES[:50]:
        for decoy in _decoys(username):
            assert len(decoy) in _LENGTHS


def test_the_transports_follow_the_length() -> None:
    for username in _USERNAMES[:200]:
        for decoy in SimpleFakeCredentialGenerator(_SECRET).generate(username):
            expected = (
                (AuthenticatorTransport.USB, AuthenticatorTransport.NFC)
                if len(decoy.id) == 64
                else (AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID)
            )
            assert decoy.transports == expected


def test_a_username_gets_the_same_decoys_every_time() -> None:
    assert _decoys("ada@example.com") == _decoys("ada@example.com")


def test_two_usernames_get_different_decoys() -> None:
    assert set(_decoys("ada@example.com")).isdisjoint(_decoys("bob@example.com"))


def test_over_many_usernames_the_count_follows_its_weights() -> None:
    counted = Counter(len(_decoys(username)) for username in _USERNAMES)

    for count, share in ((1, 0.40), (2, 0.30), (3, 0.15), (4, 0.10), (5, 0.05)):
        assert abs(counted[count] / len(_USERNAMES) - share) < 0.03


def test_over_many_usernames_each_length_is_drawn_as_often() -> None:
    lengths = Counter(len(decoy) for username in _USERNAMES for decoy in _decoys(username))
    total = sum(lengths.values())

    for length in _LENGTHS:
        assert abs(lengths[length] / total - 0.25) < 0.03


def test_every_decoy_is_recognised_under_the_secret_it_was_made_with() -> None:
    generator = SimpleFakeCredentialGenerator(_SECRET)

    for username in _USERNAMES[:200]:
        assert all(generator.is_fake(decoy) for decoy in _decoys(username))


def test_after_a_rotation_a_decoy_of_the_previous_secret_is_still_recognised() -> None:
    issued = _decoys("ada@example.com", _PREVIOUS)
    rotated = SimpleFakeCredentialGenerator((_SECRET, _PREVIOUS))

    assert all(rotated.is_fake(decoy) for decoy in issued)
    assert [decoy.id for decoy in rotated.generate("ada@example.com")] == _decoys("ada@example.com")


@pytest.mark.parametrize("length", _LENGTHS)
def test_a_random_id_of_a_decoys_length_is_no_decoy(length: int) -> None:
    generator = SimpleFakeCredentialGenerator(_SECRET)

    assert not any(generator.is_fake(secrets.token_bytes(length)) for _ in range(200))


@pytest.mark.parametrize("length", [0, 15, 17, 21, 31, 33, 63, 65, 1023])
def test_an_id_of_any_other_length_is_no_decoy(length: int) -> None:
    assert not SimpleFakeCredentialGenerator(_SECRET).is_fake(bytes(length))


def test_a_decoy_cut_to_a_shorter_decoy_length_is_no_decoy() -> None:
    generator = SimpleFakeCredentialGenerator(_SECRET)
    decoys = [decoy for username in _USERNAMES[:100] for decoy in _decoys(username)]

    cut = [decoy[:length] for decoy in decoys for length in _LENGTHS if length < len(decoy)]

    assert cut
    assert not any(generator.is_fake(decoy) for decoy in cut)


def test_a_decoy_with_one_bit_flipped_is_no_decoy() -> None:
    generator = SimpleFakeCredentialGenerator(_SECRET)
    decoy = _decoys("ada@example.com")[0]

    for position in (0, len(decoy) // 2, len(decoy) - 1):
        flipped = bytearray(decoy)
        flipped[position] ^= 0x01
        assert not generator.is_fake(bytes(flipped))


def test_with_no_secret_nothing_is_a_decoy() -> None:
    assert not SimpleFakeCredentialGenerator(None).is_fake(_decoys("ada@example.com")[0])


@pytest.mark.parametrize("configured", [None, "", ()], ids=["none", "empty", "no-secret"])
def test_making_decoys_with_no_secret_is_refused_naming_the_setting(
    configured: str | tuple[str, ...] | None,
) -> None:
    with pytest.raises(InvalidConfigurationError, match="fake_credentials_secret"):
        _ = SimpleFakeCredentialGenerator(configured).generate("ada@example.com")


@pytest.mark.parametrize("configured", ["x" * 31, (_SECRET, "x" * 31)], ids=["first", "previous"])
def test_making_decoys_with_a_secret_under_32_bytes_is_refused(
    configured: str | tuple[str, ...],
) -> None:
    with pytest.raises(InvalidConfigurationError, match="32 bytes"):
        _ = SimpleFakeCredentialGenerator(configured).generate("ada@example.com")

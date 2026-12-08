"""The secrets a trusted browser's validator is hashed with, as the setting names them."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.trusted_device._secrets import secrets_of

_SECRET = "s" * 32


def test_one_secret_is_the_one_hashing() -> None:
    assert secrets_of(_SECRET) == (_SECRET,)


def test_several_keep_their_order_the_first_hashing() -> None:
    older = "o" * 32

    assert secrets_of([_SECRET, older]) == (_SECRET, older)


@pytest.mark.parametrize("secret", [None, "", (), (_SECRET, "")])
def test_no_secret_or_an_empty_one_is_refused_naming_the_setting(secret: object) -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"trusted_device\.secret"'):
        _ = secrets_of(secret)  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type] -- the refusal is what is tested


def test_a_short_secret_is_refused_by_its_place() -> None:
    with pytest.raises(InvalidConfigurationError, match="position 1"):
        _ = secrets_of((_SECRET, "s" * 31))

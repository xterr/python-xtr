"""The user handle no user entity may ever carry."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._placeholders import (
    PLACEHOLDER_USER_HANDLE,
    refuse_placeholder_user_handle,
)
from xtr_security_webauthn.exception import InvalidDataError


def test_it_is_sixty_four_zero_bytes() -> None:
    assert PLACEHOLDER_USER_HANDLE == b"\x00" * 64


def test_it_is_longer_than_any_handle_the_shipped_generator_makes() -> None:
    assert len(PLACEHOLDER_USER_HANDLE) > 32


def test_a_user_entity_carrying_it_is_refused() -> None:
    with pytest.raises(InvalidDataError, match="placeholder"):
        refuse_placeholder_user_handle(PLACEHOLDER_USER_HANDLE)


def test_any_other_handle_passes() -> None:
    refuse_placeholder_user_handle(b"\x00" * 32)

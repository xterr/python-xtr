"""The user handle no user entity may ever carry."""

from __future__ import annotations

from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE


def test_it_is_sixty_four_zero_bytes() -> None:
    assert PLACEHOLDER_USER_HANDLE == b"\x00" * 64


def test_it_is_longer_than_any_handle_the_shipped_generator_makes() -> None:
    assert len(PLACEHOLDER_USER_HANDLE) > 32

"""The user handle no user entity may ever carry."""

from __future__ import annotations

from typing import Final

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["PLACEHOLDER_USER_HANDLE", "refuse_placeholder_user_handle"]

PLACEHOLDER_USER_HANDLE: Final = bytes(64)
"""Sixty-four zero bytes: the handle a lookup asks for when it has none to ask for.

A sign-in refused for an id the store lacks still looks up a user handle, so
that it does the same work as one refused for a real id; this is the handle it
looks up. It is longer than every handle the shipped generator makes (32 random
bytes) and refused as the handle of any user entity, so no lookup of it ever
finds one.
"""


def refuse_placeholder_user_handle(user_handle: bytes) -> None:
    """Refuse ``user_handle`` when it is the placeholder, as the handle of a user entity.

    Checked where an entity is made and again where one is stored: a store
    may be handed an entity of an application's own class, which never ran
    the shipped constructor's check.

    Raises:
        InvalidDataError: When ``user_handle`` is :data:`PLACEHOLDER_USER_HANDLE`.
    """
    if user_handle == PLACEHOLDER_USER_HANDLE:
        raise InvalidDataError("A user entity never carries the placeholder user handle.")

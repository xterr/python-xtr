"""A user's first registration, lost to another made at the same time."""

from __future__ import annotations

from typing import final

from .webauthn_error import WebauthnError

__all__ = ["RegistrationConflictError"]


@final
class RegistrationConflictError(WebauthnError):
    """A first registration whose user another registration stored first, under another handle.

    Each registration of a user holding no passkey makes them an entity with a
    new handle; two made at once each hold one, and the store keeps the first
    saved. The second's passkey would carry a handle no user holds, so it is
    refused, and the page asks for new options.
    """

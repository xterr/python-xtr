"""A value that is not what WebAuthn's data says it must be."""

from __future__ import annotations

from typing import final

from .webauthn_error import WebauthnError

__all__ = ["InvalidDataError"]


@final
class InvalidDataError(WebauthnError):
    """A credential, an option or an entity holding a value WebAuthn does not allow.

    Raised where the package reads data — a credential a browser posted, the
    options a session kept — and where a value object is built, so nothing
    malformed travels further than the place it was found. It is no
    authentication error: a caller checking a passport turns it into the
    family's generic refusal, so the message, which names the member at fault,
    stays in the log.
    """

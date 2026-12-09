"""One top-level origin a ceremony may run embedded in."""

from __future__ import annotations

from typing import final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

__all__ = ["HostTopOriginValidator"]


@final
class HostTopOriginValidator:
    """Accepts a cross-origin ceremony embedded in one configured top-level origin alone."""

    __slots__ = ("_top_origin",)

    def __init__(self, top_origin: str) -> None:
        """Accept ``top_origin``, written as the browser writes an origin: ``https://host[:port]``."""
        self._top_origin: str = top_origin

    def validate(self, top_origin: str) -> None:
        """Accept ``top_origin`` when it is the configured one.

        Raises:
            AuthenticatorResponseVerificationError: When it is another.
        """
        if top_origin != self._top_origin:
            raise AuthenticatorResponseVerificationError("The top origin is not the one allowed.")

"""The ceremony ran on an origin the configuration allows, and on no other."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

from ._origins import origin_parts

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckAllowedOrigins"]


@final
class CheckAllowedOrigins:
    """Refuses a ceremony run on an origin the configuration does not allow.

    The origins come from configuration alone — the request's own host never
    decides one. With none configured, the one origin allowed is ``https://``
    followed by the relying party id, and, for the id ``localhost``, plain
    ``http://localhost`` on any port too, for development. With subdomains
    allowed, an origin of the same scheme and port whose host is below an
    allowed one's passes.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse the client data's origin unless it is allowed.

        Raises:
            AuthenticatorResponseVerificationError: When it is not, or names no
                web origin.
        """
        origin = origin_parts(context.client_data.origin)
        if origin is None:
            raise AuthenticatorResponseVerificationError("The origin is no web origin.")
        allowed = context.allowed_origins
        if not allowed:
            rp_id = context.rp_id
            if rp_id is None:
                raise AuthenticatorResponseVerificationError(
                    "No origin is configured and the options name no relying party."
                )
            if rp_id == "localhost" and origin[:2] == ("http", "localhost"):
                return
            allowed = (f"https://{rp_id}",)
        for entry in allowed:
            parts = origin_parts(entry)
            if parts is None:
                continue
            if origin == parts:
                return
            if (
                context.allow_subdomains
                and (origin[0], origin[2]) == (parts[0], parts[2])
                and origin[1].endswith(f".{parts[1]}")
            ):
                return
        raise AuthenticatorResponseVerificationError("The origin is not one allowed.")

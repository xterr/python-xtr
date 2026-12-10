"""A response from an authenticator that failed a check of the ceremony."""

from __future__ import annotations

from typing import ClassVar

from xtr_security_core.exception import AuthenticationError, BadCredentialsError

from .webauthn_error import WebauthnError

__all__ = ["AuthenticatorResponseVerificationError"]


class AuthenticatorResponseVerificationError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    WebauthnError,
):
    """An attestation or an assertion that one step of its ceremony refused.

    Raised while a passport is checked, so it has to be an authentication
    error: the firewall turns it into the failure answer, where any other error
    would leave the login as a server error. Every failed step answers the
    client with the same public text — the family's generic one — so a client
    probing the ceremony learns nothing of which step refused it; the internal
    message names the step, for the log and the events alone.
    """

    MESSAGE_KEY: ClassVar[str] = BadCredentialsError.MESSAGE_KEY

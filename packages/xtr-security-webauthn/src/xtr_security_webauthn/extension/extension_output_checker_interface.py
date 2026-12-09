"""What a check of a ceremony's extension outputs answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions

__all__ = ["ExtensionOutputCheckerInterface"]


@runtime_checkable
class ExtensionOutputCheckerInterface(Protocol):
    """Checks what the client and the authenticator answered an extension with.

    WebAuthn asks the relying party to check the outputs of the extensions it
    asked for against what it expects; each checker covers the extensions it
    knows and lets the others pass.
    """

    def check(
        self,
        inputs: AuthenticationExtensions,
        client_outputs: AuthenticationExtensions,
        authenticator_outputs: Mapping[str, object] | None,
    ) -> None:
        """Check the outputs the ceremony carried against the ``inputs`` its options asked.

        Raises:
            AuthenticatorResponseVerificationError: When an output is refused.
        """
        ...

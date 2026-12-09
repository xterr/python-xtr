"""A credential id the server holds no passkey for."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Self, final, override

from xtr_security_core.exception import AuthenticationError, BadCredentialsError

from .webauthn_error import WebauthnError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["UnknownCredentialError"]

#: Where the message data keeps the credential id.
_CREDENTIAL_ID = "%credential_id%"


@final
class UnknownCredentialError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    WebauthnError,
):
    """A sign-in with a credential the server has no record of.

    The browser chose the credential from those its authenticator holds, so an
    id the server lacks is a passkey deleted here and left behind there. The
    error carries the id the client sent, base64url, so the answer can hand it
    back for the page to tell the browser to forget it; the id came from the
    client's own authenticator, so naming it tells nothing about users. Its
    public text is the family's generic one.

    Attributes:
        credential_id: The credential id the client sent, base64url, or
            ``None`` when rebuilt from a session that kept none.
    """

    MESSAGE_KEY: ClassVar[str] = BadCredentialsError.MESSAGE_KEY

    credential_id: str | None

    def __init__(self, credential_id: str, message: str | None = None) -> None:
        """Record the credential id the client sent.

        Args:
            credential_id: The id, base64url, as the client sent it.
            message: The internal message; says the id is unknown when left out.
        """
        self.credential_id = credential_id
        super().__init__(
            message if message is not None else "No passkey is held for the credential sent.",
            message_data={_CREDENTIAL_ID: credential_id},
        )

    @classmethod
    @override
    def from_session(cls, message_key: str, message_data: Mapping[str, object]) -> Self:
        """Rebuild the error a session kept, the credential id read back from its data."""
        error = super().from_session(message_key, message_data)
        credential_id = message_data.get(_CREDENTIAL_ID)
        error.credential_id = credential_id if isinstance(credential_id, str) else None
        return error

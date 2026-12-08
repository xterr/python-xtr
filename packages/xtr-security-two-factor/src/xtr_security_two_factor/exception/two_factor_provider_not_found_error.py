"""A code checked for a provider the application never registered."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Self, final, override

from xtr_security_core.exception import AuthenticationError

from .two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["TwoFactorProviderNotFoundError"]

#: Where the message data keeps the provider's name.
_PROVIDER = "%provider%"


@final
class TwoFactorProviderNotFoundError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    TwoFactorError,
):
    """The provider a pending token waits on is not one the application has.

    The pending token names its providers by the names they were registered
    under when the first factor succeeded; a deployment that dropped one since
    leaves a pending sign-in waiting on a provider nobody can check a code for.
    Raised while the passport is checked, so the user is answered with the
    code form and this error rather than a server error.

    Its public text names no provider; the message data does, under
    ``%provider%``, for a translation that wants to.

    Attributes:
        provider_name: The name of the provider that was asked for, or
            ``None`` when rebuilt from a session that kept none.
    """

    MESSAGE_KEY: ClassVar[str] = "Two-factor provider not found."

    provider_name: str | None

    def __init__(self, provider_name: str, message: str | None = None) -> None:
        """Record the provider that was asked for, and say so internally.

        Args:
            provider_name: The name of the provider that was asked for.
            message: The internal message; names the provider when left out.
        """
        self.provider_name = provider_name
        super().__init__(
            message
            if message is not None
            else f'The two-factor provider "{provider_name}" is not registered.',
            message_data={_PROVIDER: provider_name},
        )

    @classmethod
    @override
    def from_session(cls, message_key: str, message_data: Mapping[str, object]) -> Self:
        """Rebuild the error a session kept, the provider read back from its data."""
        error = super().from_session(message_key, message_data)
        provider_name = message_data.get(_PROVIDER)
        error.provider_name = provider_name if isinstance(provider_name, str) else None
        return error

"""A provider recording its proof under another method than it was declared with."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Self, final, override

from xtr_security_core.exception import AuthenticationError

from .two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["TwoFactorProviderMethodMismatchError"]

#: Where the message data keeps the provider's name.
_PROVIDER = "%provider%"

#: Where the message data keeps the method the provider was declared with.
_DECLARED = "%declared_method%"

#: Where the message data keeps the method the provider records its proof under.
_ACTUAL = "%actual_method%"


@final
class TwoFactorProviderMethodMismatchError(  # pyright: ignore[reportUnsafeMultipleInheritance]  -- both bases are exceptions, and the family's __init__ walks the chain to this package's base
    AuthenticationError,
    TwoFactorError,
):
    """A provider's proof would be recorded under another method than it was declared with.

    A provider is declared with the method its proof is recorded under, and
    the step weighs a sign-in's second factor by the methods declared: a
    proof recorded under any other would pass for no second factor at all, or
    for one the deployment never meant. So the step fails rather than record
    it, as the code is checked — the firewall answers with the failure
    handler — until the declaration and the provider agree.

    Its public text names nothing; the message data names the provider and
    both methods, under ``%provider%``, ``%declared_method%`` and
    ``%actual_method%``, and so does its internal message.

    Attributes:
        provider_name: The name of the provider, or ``None`` when rebuilt
            from a session that kept none.
        declared_method: The method it was declared with, or ``None``.
        actual_method: The method it records its proof under, or ``None``.
    """

    MESSAGE_KEY: ClassVar[str] = "Two-factor provider misconfigured."

    provider_name: str | None
    declared_method: str | None
    actual_method: str | None

    def __init__(self, provider_name: str, *, declared_method: str, actual_method: str) -> None:
        """Record the provider and both methods, and say so internally."""
        self.provider_name = provider_name
        self.declared_method = declared_method
        self.actual_method = actual_method
        super().__init__(
            f'The two-factor provider "{provider_name}" records its proof under '
            f'"{actual_method}", and is declared as recording it under "{declared_method}".',
            message_data={
                _PROVIDER: provider_name,
                _DECLARED: declared_method,
                _ACTUAL: actual_method,
            },
        )

    @classmethod
    @override
    def from_session(cls, message_key: str, message_data: Mapping[str, object]) -> Self:
        """Rebuild the error a session kept, the provider and both methods read back."""
        error = super().from_session(message_key, message_data)
        provider_name = message_data.get(_PROVIDER)
        declared_method = message_data.get(_DECLARED)
        actual_method = message_data.get(_ACTUAL)
        error.provider_name = provider_name if isinstance(provider_name, str) else None
        error.declared_method = declared_method if isinstance(declared_method, str) else None
        error.actual_method = actual_method if isinstance(actual_method, str) else None
        return error

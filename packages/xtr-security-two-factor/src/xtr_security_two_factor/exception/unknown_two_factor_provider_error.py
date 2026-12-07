"""A provider name that names no provider where one was looked up."""

from __future__ import annotations

from typing import final

from .two_factor_error import TwoFactorError

__all__ = ["UnknownTwoFactorProviderError"]


@final
class UnknownTwoFactorProviderError(TwoFactorError, ValueError):
    """A provider was named that the token or the registry asked knows nothing of.

    A pending token asked to prefer, or to complete, a provider it is not
    waiting on; a registry asked for a provider nobody registered. The caller
    is wrong, not the user: a request preferring an unknown provider is
    answered by ignoring the preference, and the code check reports a missing
    provider as
    :class:`~xtr_security_two_factor.exception.two_factor_provider_not_found_error.TwoFactorProviderNotFoundError`
    instead. Also a :class:`ValueError`, because a name nobody knows is a bad
    argument.

    Attributes:
        provider_name: The name that named no provider.
    """

    provider_name: str

    def __init__(self, provider_name: str, message: str | None = None) -> None:
        """Record the name that named no provider, and say why.

        Args:
            provider_name: The name that named no provider.
            message: Why it was refused, in the raise site's words; says the
                provider is unknown when left out.
        """
        self.provider_name = provider_name
        super().__init__(
            message
            if message is not None
            else f'The two-factor provider "{provider_name}" is unknown.',
        )

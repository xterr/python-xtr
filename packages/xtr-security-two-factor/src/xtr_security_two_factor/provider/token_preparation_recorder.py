"""Recording preparations on the pending token the storage holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)
from xtr_security_two_factor.exception.unexpected_token_error import UnexpectedTokenError

from .preparation_recorder_interface import PreparationRecorderInterface

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )

__all__ = ["TokenPreparationRecorder"]


@final
class TokenPreparationRecorder(PreparationRecorderInterface):
    """Records which providers were prepared on the pending token itself.

    The pending token is kept in the session between the two steps, so what
    it records lasts exactly as long as the pending sign-in: a sign-in that
    starts over holds a new token, and prepares its providers afresh.
    """

    __slots__ = ("_token_storage",)

    def __init__(self, token_storage: TokenStorageInterface) -> None:
        """Record the storage the pending token is read from.

        Args:
            token_storage: The storage of the request the pending sign-in made.
        """
        self._token_storage = token_storage

    @override
    def is_two_factor_provider_prepared(self, firewall_name: str, provider_name: str) -> bool:
        """Tell whether the pending token of ``firewall_name`` was prepared for ``provider_name``.

        Raises:
            UnexpectedTokenError: When the storage holds no pending token of
                ``firewall_name``.
        """
        return self._pending_token(firewall_name).is_two_factor_provider_prepared(provider_name)

    @override
    def set_two_factor_provider_prepared(self, firewall_name: str, provider_name: str) -> None:
        """Record on the pending token of ``firewall_name`` that ``provider_name`` was prepared.

        Raises:
            UnexpectedTokenError: When the storage holds no pending token of
                ``firewall_name``.
        """
        self._pending_token(firewall_name).set_two_factor_provider_prepared(provider_name)

    def _pending_token(self, firewall_name: str) -> TwoFactorTokenInterface:
        """Return the pending token of ``firewall_name`` the storage holds.

        A preparation is only ever recorded while a sign-in is pending, on the
        firewall it runs on; anything else in the storage means the caller did
        not check what it was preparing for.

        Raises:
            UnexpectedTokenError: When the storage holds no pending token, or
                the pending token of another firewall.
        """
        token = self._token_storage.get_token()
        if not isinstance(token, TwoFactorTokenInterface):
            raise UnexpectedTokenError(
                "The token storage holds no pending two-factor token to record a preparation on.",
            )
        if token.get_firewall_name() != firewall_name:
            raise UnexpectedTokenError(
                "The pending two-factor token belongs to the firewall "
                f'"{token.get_firewall_name()}", not to "{firewall_name}".',
            )
        return token

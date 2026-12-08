"""Proving a submitted code with the provider a pending sign-in asks for now."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_core.exception import AuthenticationError
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event.two_factor_code_check_event import TwoFactorCodeCheckEvent
from xtr_security_two_factor.event.two_factor_code_invalid_event import TwoFactorCodeInvalidEvent
from xtr_security_two_factor.event.two_factor_code_reused_event import TwoFactorCodeReusedEvent
from xtr_security_two_factor.event.two_factor_code_valid_event import TwoFactorCodeValidEvent
from xtr_security_two_factor.exception.invalid_two_factor_code_error import (
    InvalidTwoFactorCodeError,
)
from xtr_security_two_factor.exception.reused_two_factor_code_error import (
    ReusedTwoFactorCodeError,
)
from xtr_security_two_factor.exception.two_factor_provider_not_found_error import (
    TwoFactorProviderNotFoundError,
)
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )
    from xtr_security_two_factor.provider.two_factor_provider_registry import (
        TwoFactorProviderRegistry,
    )

__all__ = ["PRIORITY", "CheckTwoFactorCodeListener"]

#: The priority the code is checked at on the passport check: after every
#: check the family runs — the throttling, the user's load, the forgery token,
#: the account's state — so a code is only checked for a request those let
#: through, and after a check accepting a code of its own kind for every
#: provider (a backup code), which resolves the code first when it is one.
PRIORITY: Final = 48


@final
class CheckTwoFactorCodeListener(EventSubscriberInterface):
    """Checks the code a second step's passport carries, with the provider asked for now.

    The provider is the one the pending sign-in asks for now, found by the
    name the sign-in waits on it by; one the application no longer registers
    fails the sign-in with
    :class:`~xtr_security_two_factor.exception.two_factor_provider_not_found_error.TwoFactorProviderNotFoundError`.
    It must have been prepared — its code sent, its challenge issued — which
    the pending sign-in itself records, so a code submitted before the form
    ever sent one is refused.
    And it must record its proof under the method it was declared with: one
    recording another fails the sign-in with
    :class:`~xtr_security_two_factor.exception.TwoFactorProviderMethodMismatchError`
    before its code is checked, rather than record a proof the step does not
    weigh as the one declared.

    The check is announced before it is made, and its outcome after:
    accepted, the code is resolved and the passport states the method its
    proof is recorded under; refused, the sign-in fails with
    :class:`~xtr_security_two_factor.exception.invalid_two_factor_code_error.InvalidTwoFactorCodeError`.
    A code the provider refuses for having been accepted before — raising
    :class:`~xtr_security_two_factor.exception.reused_two_factor_code_error.ReusedTwoFactorCodeError`
    — is announced as reused, and fails the sign-in with that error.
    A code another listener already proved is left alone.

    The pending sign-in is left as it is, even for a right code: the login
    may still fail after the check — a forgery token nothing vouched for, an
    account the post-check refuses — and a provider counted proven by a login
    that failed would leave the user owing nothing, or the next provider,
    without having proven this one. The authenticator records the provider
    proven once the whole login succeeded.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, where its passports are checked.
    """

    __slots__ = ("_event_dispatcher", "_provider_registry", "_realm")

    def __init__(
        self,
        provider_registry: TwoFactorProviderRegistry,
        event_dispatcher: EventDispatcherInterface,
        *,
        realm: str = "default",
    ) -> None:
        """Record the providers, where a check is announced, and the firewall's realm.

        Args:
            provider_registry: Finds the provider by the name the pending
                sign-in waits on it by.
            event_dispatcher: Where the check and its outcome are announced.
            realm: The realm the firewall keeps its users' second factors
                under, handed to the provider.
        """
        self._provider_registry = provider_registry
        self._event_dispatcher = event_dispatcher
        self._realm = realm

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to the passport check, at :data:`PRIORITY`."""
        return {CheckPassportEvent: ("check_passport", PRIORITY)}

    async def check_passport(self, event: CheckPassportEvent) -> None:
        """Prove the code the passport carries, or fail the sign-in.

        Raises:
            AuthenticationError: When the pending sign-in asks for no provider,
                or its provider was never prepared.
            TwoFactorProviderNotFoundError: When no provider is registered
                under the name the pending sign-in waits on.
            InvalidTwoFactorCodeError: When the provider refuses the code.
            ReusedTwoFactorCodeError: When the provider refuses it for having
                been accepted before.
            TwoFactorProviderMethodMismatchError: When the provider records
                its proof under another method than it was declared with:
                the code is not even checked.
        """
        passport = event.get_passport()
        credentials = passport.get_badge(TwoFactorCodeCredentials)
        if credentials is None or credentials.is_resolved():
            return
        token = credentials.get_two_factor_token()
        provider_name = token.get_current_two_factor_provider()
        if provider_name is None:
            raise AuthenticationError("There is no two-factor provider to check a code with.")
        if not token.is_two_factor_provider_prepared(provider_name):
            raise AuthenticationError(
                f'The two-factor provider "{provider_name}" was never prepared: its code was '
                "never sent.",
            )
        provider = self._provider_of(provider_name)
        method = self._provider_registry.get_authentication_method(provider_name)
        user = await passport.get_user()
        code = credentials.get_code()
        firewall_name = token.get_firewall_name()
        _ = await self._event_dispatcher.dispatch(
            TwoFactorCodeCheckEvent(user, code, firewall_name),
        )
        try:
            valid = await provider.validate_authentication_code(user, code, self._realm)
        except ReusedTwoFactorCodeError:
            _ = await self._event_dispatcher.dispatch(
                TwoFactorCodeReusedEvent(user, code, firewall_name),
            )
            raise
        if not valid:
            _ = await self._event_dispatcher.dispatch(
                TwoFactorCodeInvalidEvent(user, code, firewall_name),
            )
            raise InvalidTwoFactorCodeError(
                f'The code submitted for the two-factor provider "{provider_name}" is not valid.',
            )
        _ = await self._event_dispatcher.dispatch(
            TwoFactorCodeValidEvent(user, code, firewall_name),
        )
        _ = passport.add_badge(AuthenticationMethodBadge(method))
        credentials.mark_resolved()

    def _provider_of(self, provider_name: str) -> TwoFactorProviderInterface:
        """Return the provider registered as ``provider_name``.

        Raises:
            TwoFactorProviderNotFoundError: When none is: a sign-in started
                before the deployment dropped it waits on it still.
        """
        try:
            return self._provider_registry.get_provider(provider_name)
        except UnknownTwoFactorProviderError as error:
            raise TwoFactorProviderNotFoundError(provider_name) from error

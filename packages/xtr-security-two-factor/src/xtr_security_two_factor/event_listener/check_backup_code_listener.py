"""Accepting a backup code wherever a second step asks for a provider's code."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent

from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event.backup_code_consumed_event import BackupCodeConsumedEvent

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
        BackupCodeManagerInterface,
    )

__all__ = ["BACKUP_CODE_METHOD", "PRIORITY", "CheckBackupCodeListener"]

#: The priority a backup code is checked at on the passport check: after every
#: check of the family, as the provider's code is, and before the provider's
#: check at 48 — so a backup code is accepted wherever a code is asked for.
PRIORITY: Final = 64

#: The method a backup code's proof is recorded under, whatever the providers
#: declare: the methods a second factor is proven by hold it while backup codes
#: are offered.
BACKUP_CODE_METHOD: Final = AuthenticationMethod.ONE_TIME_PASSWORD


@final
class CheckBackupCodeListener(EventSubscriberInterface):
    """Accepts a backup code in place of the code the current provider asks for.

    It reads the code the second step's passport carries. One of the user's
    unspent backup codes is spent — in one step, so of two sign-ins submitting
    it at once only one gets in —, the code is resolved, the passport states a
    one-time password (``otp``, as a code from an app does: RFC 8176 has no
    value of its own for a code looked up from a list), and
    :class:`~xtr_security_two_factor.event.BackupCodeConsumedEvent` is announced
    with how many codes the user has left, so the application can warn them or
    issue a new set. Any other code is left for the provider's check at 48.
    The code proves the step in place of the provider, so a provider that
    sends its code first — never asked to, by a client that went straight to
    a backup code — is not held against it.

    A backup code is spent when it is checked, before the rest of the login
    is: a login refused after it — a forgery token nothing vouched for — has
    used the code up, as it has an app's code. A code that was right is never
    handed back to be tried again.

    A plain class: the wiring registers one per firewall, on that firewall's
    own dispatcher, when the deployment offers backup codes.
    """

    __slots__ = ("_backup_code_manager", "_event_dispatcher", "_realm")

    def __init__(
        self,
        backup_code_manager: BackupCodeManagerInterface,
        event_dispatcher: EventDispatcherInterface,
        *,
        realm: str = "default",
    ) -> None:
        """Record the codes, where a spent code is announced, and the firewall's realm.

        Args:
            backup_code_manager: Checks a code and spends it.
            event_dispatcher: Where a spent code is announced.
            realm: The realm the firewall keeps its users' second factors
                under.
        """
        self._backup_code_manager = backup_code_manager
        self._event_dispatcher = event_dispatcher
        self._realm = realm

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to the passport check, at :data:`PRIORITY`."""
        return {CheckPassportEvent: ("check_passport", PRIORITY)}

    async def check_passport(self, event: CheckPassportEvent) -> None:
        """Spend the code the passport carries when it is one of the user's backup codes."""
        passport = event.get_passport()
        credentials = passport.get_badge(TwoFactorCodeCredentials)
        if credentials is None or credentials.is_resolved():
            return
        user = await passport.get_user()
        manager = self._backup_code_manager
        if not await manager.invalidate_backup_code(
            user, credentials.get_code(), realm=self._realm
        ):
            return
        _ = passport.add_badge(AuthenticationMethodBadge(BACKUP_CODE_METHOD))
        credentials.mark_resolved(in_place_of_the_provider=True)
        remaining = await manager.remaining(user, realm=self._realm)
        _ = await self._event_dispatcher.dispatch(
            BackupCodeConsumedEvent(
                user,
                remaining,
                credentials.get_two_factor_token().get_firewall_name(),
            ),
        )

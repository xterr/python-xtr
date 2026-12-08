"""Telling a user's confirmed address that their second factors changed."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_logging_contracts import NullLogger

from xtr_security_two_factor.email._failure_report import failure_report
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_event_dispatcher import SubscribedEvents
    from xtr_logging_contracts import LoggerInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

__all__ = ["FactorChangeNoticeListener"]

_ENROLLED = "enrolled"
"""What happened to a factor enrolled, replaced or issued again."""

_REMOVED = "removed"
"""What happened to a factor removed."""


@final
class FactorChangeNoticeListener(EventSubscriberInterface):
    """Tells a user's confirmed address that one of their second factors changed.

    A factor enrolled, replaced, removed, or backup codes issued again: a
    change the user made is noise to them, and one they did not make is the
    first sign that someone else holds their sign-in. The email goes to the
    address confirmed when the change is stored — to the one a replacement or
    a removal took away, which the event names, since the address replacing
    it may be the one who made the change. A user with no confirmed address
    is told nothing: there is nowhere to tell them.

    A notice that cannot be sent — whatever stops it: the transport refusing
    the email, the sender left unset, the address unreadable — is logged and
    never undoes the change, which is stored by the time it is told, nor fails
    the request that made it. The log names the error's type and the address
    masked, never the address or the transport's own words.

    Registered on the main dispatcher while codes are sent by email and
    ``email.notify_factor_changes`` is on.
    """

    __slots__ = ("_auth_code_mailer", "_email_credential_repository", "_logger")

    def __init__(
        self,
        email_credential_repository: EmailCredentialRepositoryInterface,
        auth_code_mailer: AuthCodeMailerInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Tell the addresses kept here, through ``auth_code_mailer``.

        Args:
            email_credential_repository: Where the confirmed addresses are
                read.
            auth_code_mailer: Writes and sends the notice.
            logger: Where a notice that could not be sent is reported;
                nowhere when left out.
        """
        self._email_credential_repository = email_credential_repository
        self._auth_code_mailer = auth_code_mailer
        self._logger: LoggerInterface = logger if logger is not None else NullLogger()

    @override
    def __repr__(self) -> str:
        """Name the type; what it holds says nothing a reader needs."""
        return f"{type(self).__name__}()"

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Listen to a factor enrolled and a factor removed."""
        return {
            TwoFactorEnrolledEvent: "on_enrolled",
            TwoFactorRemovedEvent: "on_removed",
        }

    async def on_enrolled(self, event: TwoFactorEnrolledEvent) -> None:
        """Tell the address confirmed — or the one replaced — that a factor was enrolled."""
        await self._tell(
            event.get_user(),
            event.get_realm(),
            event.get_provider(),
            _ENROLLED,
            event.get_replaced_recipient(),
        )

    async def on_removed(self, event: TwoFactorRemovedEvent) -> None:
        """Tell the address confirmed — or the one removed — that a factor was removed."""
        await self._tell(
            event.get_user(),
            event.get_realm(),
            event.get_provider(),
            _REMOVED,
            event.get_removed_recipient(),
        )

    async def _tell(
        self,
        user: UserInterface,
        realm: str,
        provider: str,
        change: str,
        named: str | None,
    ) -> None:
        """Send the notice to ``named``, or to the address confirmed when the event names none."""
        recipient = named
        try:
            if recipient is None:
                confirmed = await self._email_credential_repository.find(
                    realm,
                    user.get_user_identifier(),
                )
                recipient = None if confirmed is None else confirmed.get_recipient()
            if recipient is None:
                return
            await self._auth_code_mailer.send_factor_changed(
                recipient,
                user=user,
                realm=realm,
                provider=provider,
                change=change,
            )
        except Exception as error:  # noqa: BLE001 -- the change is stored: nothing its notice meets may fail the request
            self._logger.error(  # noqa: TRY400 -- the logging contract has no exception(), and the error's words must not reach the log
                "The email telling a change of a user's second factors could not be sent; the "
                "change stands.",
                {
                    "realm": realm,
                    "provider": provider,
                    "change": change,
                    **failure_report(error, recipient or ""),
                },
            )

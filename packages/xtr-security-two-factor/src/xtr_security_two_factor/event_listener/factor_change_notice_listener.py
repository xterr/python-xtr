"""Telling a user's confirmed address that their second factors changed."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_event_dispatcher import EventSubscriberInterface
from xtr_logging_contracts import NullLogger
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor.email._failure_report import failure_report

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


@final
class FactorChangeNoticeListener(EventSubscriberInterface):
    """Tells a user's confirmed address that one of their factors changed.

    A factor enrolled, replaced, removed, backup codes issued again, or a
    trusted browser forgotten: a
    change the user made is noise to them, and one they did not make is the
    first sign that someone else holds their sign-in. The email goes to the
    address confirmed when the change is stored — to the one a replacement or
    a removal took away, which the event names, since the address replacing
    it may be the one who made the change. A user with no confirmed address
    is told nothing: there is nowhere to tell them.

    It listens to the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`, which the step's
    services dispatch once a change is stored — whether a route, a console
    command or the application called them — and any other package changing
    what protects an account dispatches too: a passkey added or removed is told to
    the address confirmed in the realm the event names, as a second factor is.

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
        """Listen to every change of a user's factors, whichever package announces it."""
        return {FactorChangedEvent: "on_factor_changed"}

    async def on_factor_changed(self, event: FactorChangedEvent) -> None:
        """Tell the address confirmed — or the one the event names — that a factor changed."""
        await self._tell(
            event.get_user(),
            event.get_realm(),
            event.get_kind(),
            event.get_change(),
            event.get_notice_recipient(),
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

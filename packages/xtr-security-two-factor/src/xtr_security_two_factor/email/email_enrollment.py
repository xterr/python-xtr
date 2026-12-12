"""Enrolling an email address codes are sent to, and confirming it with a code sent there."""

from __future__ import annotations

import secrets
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose
from xtr_security_two_factor.model.email_credential import EmailCredential

from ._codes import normalised_code, resend_result_of
from ._enrolled_address import enrolled_address
from .email_two_factor_provider import EmailTwoFactorProvider

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    from .code_generator_interface import CodeGeneratorInterface
    from .email_code_hasher import EmailCodeHasher
    from .email_resend_result import EmailResendResult

__all__ = ["EmailEnrollment"]

_ENROLLMENT: Final = EmailAuthCodePurpose.ENROLLMENT
"""The purpose of every code this sends and checks."""

_KIND: Final = EmailTwoFactorProvider.ALIAS
"""The factor this enrols, as a change of it is announced."""


@final
class EmailEnrollment:
    """Enrols a user's email address: the address first, then a code proving they read it.

    :meth:`begin` checks the address, keeps it as the one the user began —
    replacing one begun before and never confirmed, never the one confirmed —
    and sends an enrolment code to it, bound to that very address: a code
    sent to one address never confirms another begun since, so the code sent
    to an address begun before proves nothing once this one is — the code
    sent now spends it, and one held back leaves it bound to an address no
    longer begun. :meth:`confirm` takes the code back:
    right, the address is confirmed, it replaces the one confirmed before, and
    from the next sign-in on the codes go there. An address begun starts no
    second step, so a user who never finished enrolling is not locked out by
    an address they never proved.

    A code is checked as a sign-in code is: by its keyed hash, a wrong one
    counted against it until it is spent, a right one spent in one step only
    one caller can win. :meth:`resend` sends the begun address a fresh code,
    under the same wait and limits as every code. :meth:`remove` forgets the
    addresses and every code sent to them.

    An address confirmed or forgotten is announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent` once stored, naming
    the address confirmed until then — the one a notice goes to, since the
    address replacing it may be someone else's. A route, a console command
    and an application's own page announce it alike.

    The address and the code sent there are stored apart, with no transaction
    between them: what keeps the enrolment safe is the binding of a code to
    the address it was sent to, and the confirmation of the address only
    while it is still the one begun. Put the routes beginning and confirming
    an enrolment behind a recent sign-in: confirming one replaces the address.
    """

    __slots__ = (
        "_clock",
        "_code_generator",
        "_credential_class",
        "_email_auth_code_repository",
        "_email_code_hasher",
        "_email_credential_repository",
        "_event_dispatcher",
        "_max_attempts",
    )

    def __init__(  # noqa: PLR0913 -- the stores, the hasher, the sender, the announcer, the tries allowed, the class and the clock
        self,
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        code_generator: CodeGeneratorInterface,
        event_dispatcher: EventDispatcherInterface,
        *,
        max_attempts: int = 5,
        credential_class: type[AbstractEmailCredential] = EmailCredential,
        clock: ClockInterface | None = None,
    ) -> None:
        """Enrol addresses kept in these stores, sending codes through ``code_generator``.

        Args:
            email_credential_repository: Where the addresses are kept.
            email_auth_code_repository: Where the codes sent are read, counted
                and spent.
            email_code_hasher: Tells a typed code from the hash kept of it.
            code_generator: Sends an enrolment code.
            event_dispatcher: Where an address confirmed or forgotten is
                announced.
            max_attempts: How many wrong codes a code takes before it is
                spent.
            credential_class: The class an address is created as.
            clock: The reader of the current instant; the system clock when
                left out.
        """
        self._email_credential_repository = email_credential_repository
        self._email_auth_code_repository = email_auth_code_repository
        self._email_code_hasher = email_code_hasher
        self._code_generator = code_generator
        self._event_dispatcher = event_dispatcher
        self._max_attempts = max_attempts
        self._credential_class = credential_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and the wrong tries a code takes."""
        return f"{type(self).__name__}(max_attempts={self._max_attempts})"

    async def begin(
        self,
        user: UserInterface,
        recipient: str,
        *,
        realm: str = "default",
    ) -> EmailResendResult:
        """Keep ``recipient`` as the address ``user`` began in ``realm``, and send it a code.

        The address confirmed before, if any, stays the one a sign-in sends
        its code to until this one is confirmed.

        Returns:
            What came of the code: sent, held back for so many seconds, or
            refused by the mailer — the address is kept begun in each case,
            and a code may be sent to it again.

        Raises:
            InvalidRecipientError: When ``recipient`` is not an email address.
            InvalidConfigurationError: When ``email.secret`` or
                ``email.sender`` is missing or unusable, or the rules an
                address is checked by are not installed.
        """
        address = enrolled_address(recipient)
        user_identifier = user.get_user_identifier()
        pending = self._credential_class(
            secrets.token_hex(16),
            realm,
            user_identifier,
            recipient=address,
            created_at=self._clock.now(),
        )
        await self._email_credential_repository.save(pending)
        return await resend_result_of(self._code_generator, user, pending, _ENROLLMENT)

    async def resend(self, user: UserInterface, *, realm: str = "default") -> EmailResendResult:
        """Send the address ``user`` began in ``realm`` a fresh enrolment code.

        Returns:
            What came of the code; nothing is sent when no address is begun.
        """
        pending = await self._email_credential_repository.find_pending(
            realm,
            user.get_user_identifier(),
        )
        return await resend_result_of(self._code_generator, user, pending, _ENROLLMENT)

    async def confirm(self, user: UserInterface, code: str, *, realm: str = "default") -> bool:
        """Confirm the address ``user`` began in ``realm`` with ``code``, and say whether it did.

        The code is weighed against the live enrolment code — unspent, not
        ended, sent to the address begun now — and, right, it is spent and the
        address confirmed, replacing the one confirmed before. A wrong code is
        counted against the live one; a code sent to an address replaced
        since, or none begun, confirms nothing.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is missing or
                unusable.
        """
        user_identifier = user.get_user_identifier()
        pending = await self._email_credential_repository.find_pending(realm, user_identifier)
        if pending is None:
            return False
        now = self._clock.now()
        live = await self._email_auth_code_repository.find_active(
            realm,
            user_identifier,
            _ENROLLMENT,
            now,
        )
        if live is None or live.get_credential_identifier() != pending.get_identifier():
            return False
        if not self._email_code_hasher.verify(
            live.get_code_hash(),
            normalised_code(code),
            purpose=_ENROLLMENT,
            realm=realm,
            user_identifier=user_identifier,
            identifier=live.get_identifier(),
        ):
            _ = await self._email_auth_code_repository.record_failure(
                live,
                self._max_attempts,
                now,
            )
            return False
        if not await self._email_auth_code_repository.spend(live, now):
            return False
        replaced = await self._email_credential_repository.find(realm, user_identifier)
        if not await self._email_credential_repository.confirm(pending, now):
            return False
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(
                user,
                realm,
                _KIND,
                "enrolled",
                notice_recipient=None if replaced is None else replaced.get_recipient(),
            ),
        )
        return True

    async def remove(self, user: UserInterface, *, realm: str = "default") -> bool:
        """Forget every address of ``user`` in ``realm``, and every code sent to them.

        The codes go first, so a sign-in code still live stops working before
        the address it was sent to is gone; from the next sign-in on, no code
        is sent by email.

        Returns:
            Whether an address was confirmed or begun.
        """
        user_identifier = user.get_user_identifier()
        confirmed = await self._email_credential_repository.find(realm, user_identifier)
        begun = await self._email_credential_repository.find_pending(realm, user_identifier)
        await self._email_auth_code_repository.remove_all(realm, user_identifier)
        await self._email_credential_repository.remove_all(realm, user_identifier)
        if confirmed is None and begun is None:
            return False
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(
                user,
                realm,
                _KIND,
                "removed",
                notice_recipient=None if confirmed is None else confirmed.get_recipient(),
            ),
        )
        return True

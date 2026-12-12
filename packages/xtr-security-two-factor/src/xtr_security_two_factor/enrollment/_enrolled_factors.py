"""What a user enrolled, read through the repositories of the factors a deployment keeps.

The enrolment routes ask three things of what a user holds: the status a page
shows, whether a factor stands behind the user's sign-in at all — a session
that proved none while one exists cannot change the factors — and, when the
last factor is removed, whether the backup codes go with it. A factor the
deployment does not keep is handed no repository, and holds nothing.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor.email._masked_recipient import masked_recipient

from .two_factor_enrollment_status import TwoFactorEnrollmentStatus

if TYPE_CHECKING:
    from xtr_event_dispatcher_contracts import EventDispatcherInterface

    from xtr_security_two_factor.repository.backup_code_repository_interface import (
        BackupCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )

__all__ = ["EnrolledFactors"]

_BACKUP_CODES: Final = "backup_codes"
"""What the backup codes dropped are announced as, on the family's event."""


@final
class EnrolledFactors:
    """Reads what a user enrolled, and drops the backup codes no factor stands beside.

    Backup codes finish a step a factor started: with no factor left they
    finish nothing, and a set kept would come back to life with the next
    factor enrolled. So the last factor removed takes the backup codes with
    it — announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`, as the revoker
    announces codes it forgets.
    """

    __slots__ = (
        "_backup_code_repository",
        "_email_credential_repository",
        "_event_dispatcher",
        "_totp_credential_repository",
    )

    def __init__(
        self,
        event_dispatcher: EventDispatcherInterface,
        *,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
    ) -> None:
        """Read the factors kept in the repositories handed in.

        Args:
            event_dispatcher: Where the backup codes dropped are announced.
            totp_credential_repository: Where the authenticator-app enrolments
                are kept, or ``None`` when the deployment keeps none.
            email_credential_repository: Where the addresses codes are sent to
                are kept, or ``None`` when the deployment sends none.
            backup_code_repository: Where the backup codes are kept, or
                ``None`` when the deployment keeps none.
        """
        self._event_dispatcher = event_dispatcher
        self._totp_credential_repository = totp_credential_repository
        self._email_credential_repository = email_credential_repository
        self._backup_code_repository = backup_code_repository

    @override
    def __repr__(self) -> str:
        """Name the type; what it reads says nothing a reader needs."""
        return f"{type(self).__name__}()"

    async def status(self, realm: str, user_identifier: str) -> TwoFactorEnrollmentStatus:
        """Return which factors ``user_identifier`` holds and began in ``realm``."""
        totp = self._totp_credential_repository
        emails = self._email_credential_repository
        backup_codes = self._backup_code_repository
        confirmed = None if emails is None else await emails.find(realm, user_identifier)
        begun = None if emails is None else await emails.find_pending(realm, user_identifier)
        recipient = None if confirmed is None else masked_recipient(confirmed.get_recipient())
        pending = None if begun is None else masked_recipient(begun.get_recipient())
        return TwoFactorEnrollmentStatus(
            totp_offered=totp is not None,
            totp_confirmed=totp is not None and await totp.find(realm, user_identifier) is not None,
            totp_pending=totp is not None
            and await totp.find_pending(realm, user_identifier) is not None,
            backup_codes_offered=backup_codes is not None,
            backup_codes_remaining=0
            if backup_codes is None
            else len(await backup_codes.find_unused(realm, user_identifier)),
            email_offered=emails is not None,
            email_recipient=recipient,
            email_pending_recipient=pending,
        )

    async def holds_a_factor(self, realm: str, user_identifier: str) -> bool:
        """Tell whether ``user_identifier`` confirmed a factor that starts a second step."""
        if (
            self._totp_credential_repository is not None
            and await self._totp_credential_repository.find(realm, user_identifier) is not None
        ):
            return True
        return await self.confirmed_recipient(realm, user_identifier) is not None

    async def confirmed_recipient(self, realm: str, user_identifier: str) -> str | None:
        """Return the address ``user_identifier`` confirmed in ``realm``, whole, or ``None``."""
        if self._email_credential_repository is None:
            return None
        confirmed = await self._email_credential_repository.find(realm, user_identifier)
        return None if confirmed is None else confirmed.get_recipient()

    async def drop_backup_codes_unless_a_factor_is_left(
        self,
        realm: str,
        user_identifier: str,
    ) -> bool:
        """Forget the backup codes of ``user_identifier`` once no factor is left; say whether so.

        Codes dropped are announced; a user who held none hears nothing.
        """
        codes = self._backup_code_repository
        if codes is None or await self.holds_a_factor(realm, user_identifier):
            return False
        held = bool(await codes.find_unused(realm, user_identifier))
        await codes.remove_all(realm, user_identifier)
        if held:
            _ = await self._event_dispatcher.dispatch(
                FactorChangedEvent(InMemoryUser(user_identifier), realm, _BACKUP_CODES, "removed"),
            )
        return True

"""What a user enrolled, read through the repositories of the factors a deployment keeps.

The enrolment routes ask three things of what a user holds: the status a page
shows, whether a factor stands behind the user's sign-in at all — a session
that proved none while one exists cannot change the factors — and, when the
last factor is removed, whether the backup codes go with it. A factor the
deployment does not keep is handed no repository, and holds nothing.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.email._masked_recipient import masked_recipient

from .two_factor_enrollment_status import TwoFactorEnrollmentStatus

if TYPE_CHECKING:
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


@final
class EnrolledFactors:
    """Reads what a user enrolled, and drops the backup codes no factor stands beside.

    Backup codes finish a step a factor started: with no factor left they
    finish nothing, and a set kept would come back to life with the next
    factor enrolled. So the last factor removed takes the backup codes with
    it.
    """

    __slots__ = (
        "_backup_code_repository",
        "_email_credential_repository",
        "_totp_credential_repository",
    )

    def __init__(
        self,
        *,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
    ) -> None:
        """Read the factors kept in the repositories handed in.

        Args:
            totp_credential_repository: Where the authenticator-app enrolments
                are kept, or ``None`` when the deployment keeps none.
            email_credential_repository: Where the addresses codes are sent to
                are kept, or ``None`` when the deployment sends none.
            backup_code_repository: Where the backup codes are kept, or
                ``None`` when the deployment keeps none.
        """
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
        """Forget the backup codes of ``user_identifier`` once no factor is left; say whether so."""
        if self._backup_code_repository is None or await self.holds_a_factor(
            realm,
            user_identifier,
        ):
            return False
        await self._backup_code_repository.remove_all(realm, user_identifier)
        return True

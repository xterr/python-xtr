"""A credential's backup eligibility, fixed at registration, never changes."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckBackupEligibilityIsUnchanged"]


@final
class CheckBackupEligibilityIsUnchanged:
    """Refuses a sign-in reporting another backup eligibility than the registration did.

    Whether a credential may be synced is fixed when it is made; a sign-in
    reporting otherwise is not the credential that was registered.
    """

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse a backup-eligible flag that is not the record's.

        Raises:
            AuthenticatorResponseVerificationError: When it differs.
        """
        eligible = context.stored_record().is_backup_eligible()
        if context.authenticator_data.backup_eligible != eligible:
            raise AuthenticatorResponseVerificationError(
                "The credential's backup eligibility changed."
            )

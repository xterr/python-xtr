"""A credential that may not be synced is never reported synced."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckBackupBitsAreConsistent"]


@final
class CheckBackupBitsAreConsistent:
    """Refuses authenticator data saying a credential that may not be synced is synced."""

    __slots__ = ()

    def process(self, context: CeremonyContext) -> None:
        """Refuse the backup-state flag set without the backup-eligible one.

        Raises:
            AuthenticatorResponseVerificationError: When it is.
        """
        data = context.authenticator_data
        if data.backup_state and not data.backup_eligible:
            raise AuthenticatorResponseVerificationError(
                "A credential that may not be synced is reported synced."
            )

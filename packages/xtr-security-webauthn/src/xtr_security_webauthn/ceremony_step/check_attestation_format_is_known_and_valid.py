"""The attestation statement is of a format accepted, and verifies in it."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.attestation_statement.attestation_statement_support_manager import (
    AttestationStatementSupportManager,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext

__all__ = ["CheckAttestationFormatIsKnownAndValid"]


@final
class CheckAttestationFormatIsKnownAndValid:
    """Refuses a statement of a format not accepted, or one that does not verify in its format.

    Records what the statement proved — its type and its certificates — for
    the trust check and the record.
    """

    __slots__ = ("_supports",)

    def __init__(self, supports: AttestationStatementSupportManager | None = None) -> None:
        """Accept the formats ``supports`` verifies, or every shipped one."""
        self._supports: AttestationStatementSupportManager = (
            supports if supports is not None else AttestationStatementSupportManager()
        )

    def process(self, context: CeremonyContext) -> None:
        """Verify the statement in its format; record its type and trust path.

        Raises:
            UnsupportedFeatureError: When the format is not accepted.
            AttestationStatementError: When the statement does not verify.
            AuthenticatorResponseVerificationError: When there is no
                attestation object.
        """
        attestation_object = context.attestation_object
        if attestation_object is None:
            raise AuthenticatorResponseVerificationError("The registration has no attestation.")
        statement = self._supports.get(attestation_object.fmt).verify(
            context.attestation_response().attestation_object, context.client_data_hash()
        )
        context.attestation_type = statement.attestation_type
        context.attestation_algorithm = statement.algorithm
        context.trust_path = statement.trust_path

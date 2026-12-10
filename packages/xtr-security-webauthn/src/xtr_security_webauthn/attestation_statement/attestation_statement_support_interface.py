"""What a verifier of one attestation format answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .attestation_statement import AttestationStatement

__all__ = ["AttestationStatementSupportInterface"]


@runtime_checkable
class AttestationStatementSupportInterface(Protocol):
    """Verifies the attestation statements of one format.

    A registration whose format no support is registered for is refused: an
    application narrows the formats it accepts by registering fewer.
    """

    def name(self) -> str:
        """Return the format, as an attestation object names it in ``fmt``."""
        ...

    def verify(self, attestation_object: bytes, client_data_hash: bytes) -> AttestationStatement:
        """Verify the statement in ``attestation_object``, signed over ``client_data_hash``.

        Raises:
            AuthenticatorResponseVerificationError: When the object does not
                parse, or its statement does not verify (an
                :class:`~xtr_security_webauthn.exception.AttestationStatementError`).
            UnsupportedFeatureError: When the statement is of another format,
                or uses something the format's verifier does not implement.
        """
        ...

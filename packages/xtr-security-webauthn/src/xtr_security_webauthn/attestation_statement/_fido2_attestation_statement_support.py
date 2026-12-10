"""The verification every shipped format shares: python-fido2's, through the adapter."""

from __future__ import annotations

from typing import ClassVar

from xtr_security_webauthn._fido2 import read_attestation_object, verify_attestation
from xtr_security_webauthn.exception.unsupported_feature_error import UnsupportedFeatureError

from .attestation_statement import AttestationStatement

__all__ = ["Fido2AttestationStatementSupport"]


class Fido2AttestationStatementSupport:
    """Verifies the attestation statements of the format its subclass names.

    Each shipped format is one subclass naming it, so an application lists the
    formats it accepts by listing the supports; the verification itself is
    python-fido2's, behind the package's one adapter.
    """

    __slots__: tuple[str, ...] = ()

    FORMAT: ClassVar[str] = ""

    def name(self) -> str:
        """Return the format this support verifies."""
        return self.FORMAT

    def verify(self, attestation_object: bytes, client_data_hash: bytes) -> AttestationStatement:
        """Verify the statement, which must be of this support's format.

        Raises:
            AuthenticatorResponseVerificationError: When the object does not
                parse, or its statement does not verify.
            UnsupportedFeatureError: When the statement is of another format,
                or uses a scheme python-fido2 does not implement.
        """
        fmt = read_attestation_object(attestation_object).fmt
        if fmt != self.FORMAT:
            raise UnsupportedFeatureError(
                f"The {self.FORMAT!r} support was handed a {fmt!r} statement."
            )
        attestation_type, trust_path, algorithm = verify_attestation(
            attestation_object, client_data_hash
        )
        return AttestationStatement(
            fmt=fmt,
            attestation_type=attestation_type,
            trust_path=trust_path,
            algorithm=algorithm,
        )

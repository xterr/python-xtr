"""The column an attestation's certificates are kept in."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from xtr_security_webauthn._base64url import base64url, decoded_base64url
from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

if TYPE_CHECKING:
    from sqlalchemy import Dialect

__all__ = ["TrustPath"]

_SEPARATOR = ","
"""What parts one certificate from the next: base64url never writes one."""


@final
class TrustPath(TypeDecorator[tuple[bytes, ...]]):
    """Stores an attestation's certificates, DER, as base64url texts comma-separated, leaf first.

    The chain is kept for the record — it is what an administrator inspects
    to learn which authenticator made a passkey — and read and written whole,
    so one text keeps it on every database, and never needs a table of its own.
    """

    impl = Text
    cache_ok = True

    @override
    def process_bind_param(self, value: tuple[bytes, ...] | None, dialect: Dialect) -> str | None:
        """Write each certificate as base64url, comma-separated; none as empty text."""
        del dialect
        if value is None:
            return None

        return _SEPARATOR.join(base64url(certificate) for certificate in value)

    @override
    def process_result_value(self, value: str | None, dialect: Dialect) -> tuple[bytes, ...] | None:
        """Read the certificates back, in the order written.

        Raises:
            InvalidDataError: When the text holds anything but base64url.
        """
        del dialect
        if value is None:
            return None
        certificates: list[bytes] = []
        for written in filter(None, value.split(_SEPARATOR)):
            certificate = decoded_base64url(written)
            if certificate is None:
                raise InvalidDataError(
                    "A stored trust path holds a certificate that is no base64url."
                )
            certificates.append(certificate)

        return tuple(certificates)

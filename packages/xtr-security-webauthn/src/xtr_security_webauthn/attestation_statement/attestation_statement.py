"""What an attestation statement proved, once verified in its format."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_security_webauthn.attestation_type import AttestationType

__all__ = ["AttestationStatement"]


@final
@dataclass(frozen=True, slots=True)
class AttestationStatement:
    """A verified attestation statement: its format, the type it proved, its certificates.

    Whether the certificates end at a root the application trusts is weighed
    apart, by the ceremony step that decides trust.

    Attributes:
        fmt: The statement's format.
        attestation_type: What the statement proved.
        trust_path: The statement's certificates, DER, leaf first; empty for
            ``none`` and self attestation.
        algorithm: The COSE algorithm the statement was signed with, or
            ``None`` when it names none.
    """

    fmt: str
    attestation_type: AttestationType
    trust_path: tuple[bytes, ...]
    algorithm: int | None

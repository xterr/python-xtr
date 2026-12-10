"""A registration's attestation object, as the server reads it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from xtr_security_webauthn.authenticator_data import AuthenticatorData

__all__ = ["AttestationObject"]


@final
@dataclass(frozen=True, slots=True)
class AttestationObject:
    """What a registration's authenticator sent: its data, and a statement in a named format.

    The statement itself is verified where it is read, from the attestation
    object's bytes as sent, so only what the ceremony steps read is kept here.

    Attributes:
        fmt: The attestation statement's format: ``none``, ``packed``,
            ``fido-u2f``, ``tpm``, ``apple`` or another the package refuses.
        authenticator_data: The authenticator data, the new credential in it.
    """

    fmt: str
    authenticator_data: AuthenticatorData

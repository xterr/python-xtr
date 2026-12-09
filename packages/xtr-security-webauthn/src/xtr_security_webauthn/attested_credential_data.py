"""The credential a registration made, as its authenticator data carries it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from uuid import UUID

__all__ = ["AttestedCredentialData"]


@final
@dataclass(frozen=True, slots=True)
class AttestedCredentialData:
    """The new credential an authenticator reports in a registration's authenticator data.

    Attributes:
        aaguid: The authenticator's model, as its maker numbered it; all zeros
            when the authenticator does not say.
        credential_id: The id the authenticator gave the credential.
        public_key: The credential's public key as a CBOR-encoded COSE key,
            which is how it is stored and later checks signatures.
    """

    aaguid: UUID
    credential_id: bytes
    public_key: bytes

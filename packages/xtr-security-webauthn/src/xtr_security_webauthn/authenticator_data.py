"""What an authenticator says about a ceremony, as the server reads it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_webauthn.attested_credential_data import AttestedCredentialData

__all__ = ["AuthenticatorData"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorData:
    """The authenticator's own account of a ceremony, covered by its signature.

    Attributes:
        rp_id_hash: The SHA-256 of the relying party id the credential is
            bound to.
        user_present: Whether the user touched or otherwise showed presence.
        user_verified: Whether the authenticator verified its user — a PIN, a
            fingerprint, a face.
        backup_eligible: Whether the credential may be synced to other
            devices; fixed for its lifetime.
        backup_state: Whether the credential is synced now.
        sign_count: The authenticator's signature counter; zero for one that
            does not count, as synced passkeys do not.
        attested_credential_data: The new credential, in a registration's
            data; ``None`` in a sign-in's.
        extensions: The authenticator extensions' outputs, by name, or
            ``None`` when there are none.
    """

    rp_id_hash: bytes
    user_present: bool
    user_verified: bool
    backup_eligible: bool
    backup_state: bool
    sign_count: int
    attested_credential_data: AttestedCredentialData | None = None
    extensions: Mapping[str, object] | None = None

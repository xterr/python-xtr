"""What a stored credential record answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

    from xtr_security_webauthn.attestation_type import AttestationType
    from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )

__all__ = ["CredentialRecordInterface"]


@runtime_checkable
class CredentialRecordInterface(Protocol):
    """A passkey a user registered, as the relying party keeps it.

    What WebAuthn asks a relying party to store with a credential — its id, its
    public key, its signature counter, its backup flags — together with what
    the registration's attestation proved, which decides the proof a sign-in
    records, and what the package needs to refuse a replayed sign-in.

    Every value is a plain one — bytes, text, a whole number, an instant — so a
    store of any kind keeps it as it stands.

    A store changes a record with conditional statements of its own; when one
    wins, the record it was handed learns the change through :meth:`use` or
    :meth:`rename`, so a caller holding it reads what was stored.
    """

    def get_credential_id(self) -> bytes:
        """Return the credential id the authenticator attested."""
        ...

    def get_user_handle(self) -> bytes:
        """Return the handle of the user the credential signs in."""
        ...

    def get_public_key(self) -> bytes:
        """Return the credential's public key, a CBOR-encoded COSE key."""
        ...

    def get_sign_count(self) -> int:
        """Return the signature counter last accepted; zero where the authenticator counts none."""
        ...

    def get_transports(self) -> tuple[AuthenticatorTransport, ...]:
        """Return how the browser reached the authenticator when the passkey was made."""
        ...

    def get_aaguid(self) -> UUID:
        """Return the authenticator's model, all zeros when it did not say."""
        ...

    def get_attestation_format(self) -> str:
        """Return the format of the registration's attestation statement."""
        ...

    def get_attestation_type(self) -> AttestationType:
        """Return what the registration's attestation proved."""
        ...

    def is_attestation_trusted(self) -> bool:
        """Tell whether the attestation verified against a configured trust anchor."""
        ...

    def get_trust_path(self) -> tuple[bytes, ...]:
        """Return the attestation's certificates, DER, leaf first."""
        ...

    def is_backup_eligible(self) -> bool:
        """Tell whether the credential may be synced to other devices."""
        ...

    def is_backed_up(self) -> bool:
        """Tell whether the credential was synced when it was last used."""
        ...

    def is_uv_initialized(self) -> bool:
        """Tell whether the authenticator has verified its user for this credential."""
        ...

    def is_discoverable(self) -> bool | None:
        """Tell whether the authenticator keeps the credential, ``None`` when it did not say."""
        ...

    def get_rp_id(self) -> str | None:
        """Return the relying party id the credential was made for."""
        ...

    def get_label(self) -> str:
        """Return the name the user gave the passkey, empty when none."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the passkey was registered."""
        ...

    def get_last_used_at(self) -> datetime | None:
        """Return when the passkey last signed in, or ``None``."""
        ...

    def get_usage_count(self) -> int:
        """Return how many sign-ins the passkey made, which a store compares before adding one."""
        ...

    def get_last_challenge_digest(self) -> str | None:
        """Return the SHA-256 of the challenge last accepted, base64url, or ``None``."""
        ...

    def use(
        self,
        *,
        challenge_digest: str,
        sign_count: int,
        backup_state: bool,
        uv_initialized: bool,
        used_at: datetime,
    ) -> Self:
        """Record one accepted sign-in: count it, and keep what it reported; answer the record."""
        ...

    def rename(self, label: str) -> Self:
        """Give the passkey ``label``, composed and trimmed; answer the record."""
        ...

    def to_public_key_credential_descriptor(self) -> PublicKeyCredentialDescriptor:
        """Return the credential as options name it to the browser."""
        ...

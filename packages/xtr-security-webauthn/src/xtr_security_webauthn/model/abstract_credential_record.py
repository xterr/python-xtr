"""The stored credential record every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Self, override
from uuid import UUID

from xtr_security_webauthn._digest import digest
from xtr_security_webauthn._label import normalized_label
from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport

__all__ = ["AbstractCredentialRecord"]

_NO_MODEL: Final = UUID(int=0)


# Deliberately not a subclass of CredentialRecordInterface, although it
# satisfies it: an application maps its own class on this base together with a
# declarative base of its own, and a contract built by the typing machinery
# cannot share a class with a mapped base built by a different one — the two
# metaclasses collide and the application's class cannot be defined at all.
# Every reader here takes the contract, so nothing is lost by not declaring it.
class AbstractCredentialRecord:
    """Holds a registered passkey, and nothing about how it is stored.

    The base an application extends when its records need columns of their
    own; :class:`~xtr_security_webauthn.model.credential_record.CredentialRecord`
    is the one shipped, and a deployment that needs no more uses it.

    A record starts as its registration left it: never used, its counter at
    what the authenticator reported, its label empty until the user names it.
    A label is kept composed and trimmed, and one breaking the label rules is
    refused, whether it comes with the record or in a rename.

    Beside the credential id the record keeps its digest, which a database
    finds it by: an id may be longer than a key some databases index.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(  # noqa: PLR0913 -- one parameter per value WebAuthn asks a relying party to store
        self,
        credential_id: bytes,
        user_handle: bytes,
        public_key: bytes,
        *,
        created_at: datetime,
        sign_count: int = 0,
        transports: tuple[AuthenticatorTransport, ...] = (),
        aaguid: UUID = _NO_MODEL,
        attestation_format: str = "none",
        attestation_type: AttestationType = AttestationType.NONE,
        attestation_trusted: bool = False,
        trust_path: tuple[bytes, ...] = (),
        backup_eligible: bool = False,
        backup_state: bool = False,
        uv_initialized: bool = False,
        discoverable: bool | None = None,
        rp_id: str | None = None,
        label: str = "",
        last_used_at: datetime | None = None,
        usage_count: int = 0,
        last_challenge_digest: str | None = None,
    ) -> None:
        """Keep the credential ``credential_id`` of the user ``user_handle``.

        Args:
            credential_id: The credential id the authenticator attested.
            user_handle: The handle of the user the credential signs in.
            public_key: The credential's public key, a CBOR-encoded COSE key.
            created_at: When the passkey was registered.
            sign_count: The signature counter last accepted.
            transports: How the browser reached the authenticator.
            aaguid: The authenticator's model.
            attestation_format: The attestation statement's format.
            attestation_type: What the attestation proved.
            attestation_trusted: Whether it verified against a trust anchor.
            trust_path: The attestation's certificates, DER, leaf first.
            backup_eligible: Whether the credential may be synced.
            backup_state: Whether it was synced when last used.
            uv_initialized: Whether the authenticator has verified its user.
            discoverable: Whether the authenticator keeps the credential.
            rp_id: The relying party id it was made for.
            label: The name the user gave it, or empty.
            last_used_at: When it last signed in.
            usage_count: How many sign-ins it made.
            last_challenge_digest: The SHA-256 of the challenge last accepted,
                base64url.

        Raises:
            InvalidDataError: When ``label`` breaks the label rules.
        """
        self._credential_id: bytes = credential_id
        self._credential_id_digest: str = digest(credential_id)
        self._user_handle: bytes = user_handle
        self._public_key: bytes = public_key
        self._created_at: datetime = created_at
        self._sign_count: int = sign_count
        self._transports: tuple[AuthenticatorTransport, ...] = transports
        self._aaguid: UUID = aaguid
        self._attestation_format: str = attestation_format
        self._attestation_type: AttestationType = attestation_type
        self._attestation_trusted: bool = attestation_trusted
        self._trust_path: tuple[bytes, ...] = trust_path
        self._backup_eligible: bool = backup_eligible
        self._backup_state: bool = backup_state
        self._uv_initialized: bool = uv_initialized
        self._discoverable: bool | None = discoverable
        self._rp_id: str | None = rp_id
        self._label: str = normalized_label(label) if label else ""
        self._last_used_at: datetime | None = last_used_at
        self._usage_count: int = usage_count
        self._last_challenge_digest: str | None = last_challenge_digest

    def get_credential_id(self) -> bytes:
        """Return the credential id the authenticator attested."""
        return self._credential_id

    def get_user_handle(self) -> bytes:
        """Return the handle of the user the credential signs in."""
        return self._user_handle

    def get_public_key(self) -> bytes:
        """Return the credential's public key, a CBOR-encoded COSE key."""
        return self._public_key

    def get_sign_count(self) -> int:
        """Return the signature counter last accepted."""
        return self._sign_count

    def get_transports(self) -> tuple[AuthenticatorTransport, ...]:
        """Return how the browser reached the authenticator when the passkey was made."""
        return self._transports

    def get_aaguid(self) -> UUID:
        """Return the authenticator's model, all zeros when it did not say."""
        return self._aaguid

    def get_attestation_format(self) -> str:
        """Return the format of the registration's attestation statement."""
        return self._attestation_format

    def get_attestation_type(self) -> AttestationType:
        """Return what the registration's attestation proved."""
        return self._attestation_type

    def is_attestation_trusted(self) -> bool:
        """Tell whether the attestation verified against a configured trust anchor."""
        return self._attestation_trusted

    def get_trust_path(self) -> tuple[bytes, ...]:
        """Return the attestation's certificates, DER, leaf first."""
        return self._trust_path

    def is_backup_eligible(self) -> bool:
        """Tell whether the credential may be synced to other devices."""
        return self._backup_eligible

    def is_backed_up(self) -> bool:
        """Tell whether the credential was synced when it was last used."""
        return self._backup_state

    def is_uv_initialized(self) -> bool:
        """Tell whether the authenticator has verified its user for this credential."""
        return self._uv_initialized

    def is_discoverable(self) -> bool | None:
        """Tell whether the authenticator keeps the credential, ``None`` when it did not say."""
        return self._discoverable

    def get_rp_id(self) -> str | None:
        """Return the relying party id the credential was made for."""
        return self._rp_id

    def get_label(self) -> str:
        """Return the name the user gave the passkey, empty when none."""
        return self._label

    def get_created_at(self) -> datetime:
        """Return when the passkey was registered."""
        return self._created_at

    def get_last_used_at(self) -> datetime | None:
        """Return when the passkey last signed in, or ``None``."""
        return self._last_used_at

    def get_usage_count(self) -> int:
        """Return how many sign-ins the passkey made."""
        return self._usage_count

    def get_last_challenge_digest(self) -> str | None:
        """Return the SHA-256 of the challenge last accepted, base64url, or ``None``."""
        return self._last_challenge_digest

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
        self._usage_count += 1
        self._last_challenge_digest = challenge_digest
        self._sign_count = sign_count
        self._backup_state = backup_state
        self._uv_initialized = uv_initialized
        self._last_used_at = used_at

        return self

    def rename(self, label: str) -> Self:
        """Give the passkey ``label``, composed and trimmed; answer the record.

        Raises:
            InvalidDataError: When ``label`` breaks the label rules; the
                record keeps its label then.
        """
        self._label = normalized_label(label)

        return self

    def to_public_key_credential_descriptor(self) -> PublicKeyCredentialDescriptor:
        """Return the credential as options name it to the browser."""
        return PublicKeyCredentialDescriptor(id=self._credential_id, transports=self._transports)

    @override
    def __repr__(self) -> str:
        """Name the type and the credential, masked: never the key or the user."""
        return f"{type(self).__name__}(credential_id={masked(self._credential_id)!r})"

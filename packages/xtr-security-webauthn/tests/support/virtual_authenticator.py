"""An authenticator in memory: registrations and assertions as a browser would post them.

It answers both ceremonies the way a real authenticator and browser do — the
client data, the authenticator data, the attestation, the signature — and every
part a ceremony step checks can be switched to what an attacker or a broken
client would send: the flags, the counter, the origin, the top origin, the RP
id, the user handle, the extensions, a raw id differing from the attested one,
a signature of the test's own.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

from tests.support.cbor import encode
from tests.support.cose import cose_key

if TYPE_CHECKING:
    from tests.support.certificates import CertificateAuthority

__all__ = ["EDDSA", "ES256", "Flags", "VirtualAuthenticator", "VirtualCredential"]

ES256: Final = -7
EDDSA: Final = -8

_UP: Final = 0x01
_UV: Final = 0x04
_BE: Final = 0x08
_BS: Final = 0x10
_AT: Final = 0x40
_ED: Final = 0x80
_NO_MODEL: Final = bytes(16)


@dataclass(frozen=True, slots=True)
class Flags:
    """The flags an authenticator sets in its data: by default, a verified, device-bound key."""

    user_present: bool = True
    user_verified: bool = True
    backup_eligible: bool = False
    backup_state: bool = False

    def byte(self, *, attested: bool, extended: bool) -> int:
        """Return the flags byte, with the attested-data and extension-data bits as asked."""
        return (
            (_UP if self.user_present else 0)
            | (_UV if self.user_verified else 0)
            | (_BE if self.backup_eligible else 0)
            | (_BS if self.backup_state else 0)
            | (_AT if attested else 0)
            | (_ED if extended else 0)
        )


@dataclass(slots=True)
class VirtualCredential:
    """A credential the virtual authenticator holds: its id, its key, its user and its count."""

    credential_id: bytes
    private_key: ec.EllipticCurvePrivateKey | ed25519.Ed25519PrivateKey
    user_handle: bytes
    sign_count: int

    @property
    def public_key(self) -> bytes:
        """The credential's public key as the CBOR-encoded COSE key it is stored as."""
        return cose_key(self.private_key.public_key())

    def sign(self, data: bytes) -> bytes:
        """Return the credential's signature over ``data``."""
        if isinstance(self.private_key, ed25519.Ed25519PrivateKey):
            return self.private_key.sign(data)
        return self.private_key.sign(data, ec.ECDSA(hashes.SHA256()))


class VirtualAuthenticator:
    """Makes credentials and signs with them for one relying party, as switched per call."""

    def __init__(
        self,
        *,
        rp_id: str = "testserver",
        aaguid: bytes = _NO_MODEL,
        algorithm: int = ES256,
        certificate_authority: CertificateAuthority | None = None,
        counting: bool = True,
    ) -> None:
        """Answer for ``rp_id``, as a model ``aaguid`` making keys of ``algorithm``.

        Args:
            rp_id: The relying party the credentials are made for; the origin
                defaults to ``https://<rp_id>``.
            aaguid: The authenticator's model.
            algorithm: ``ES256`` (P-256) or ``EDDSA`` (Ed25519).
            certificate_authority: Certifies the key of a basic attestation.
            counting: Whether each assertion counts one more signature; an
                authenticator that does not count answers zero, as a synced
                passkey does.
        """
        self.rp_id: str = rp_id
        self.aaguid: bytes = aaguid
        self.algorithm: int = algorithm
        self.certificate_authority: CertificateAuthority | None = certificate_authority
        self.counting: bool = counting

    def create(
        self,
        challenge: bytes,
        user_handle: bytes,
        *,
        attestation: Literal["none", "self", "basic"] = "none",
        flags: Flags | None = None,
        sign_count: int = 0,
        origin: str | None = None,
        top_origin: str | None = None,
        cross_origin: bool | None = None,
        rp_id: str | None = None,
        client_data_type: str = "webauthn.create",
        credential_id: bytes | None = None,
        raw_id: bytes | None = None,
        transports: tuple[str, ...] = ("internal", "hybrid"),
        resident_key: bool | None = True,
        client_extension_results: dict[str, object] | None = None,
        authenticator_extensions: dict[str, object] | None = None,
    ) -> tuple[dict[str, object], VirtualCredential]:
        """Return the JSON a browser posts for a registration, and the credential made.

        ``resident_key`` is what ``credProps.rk`` reports, left out when
        ``None`` or when ``client_extension_results`` is given instead.
        """
        flags = flags or Flags()
        credential = VirtualCredential(
            credential_id=credential_id if credential_id is not None else secrets.token_bytes(32),
            private_key=(
                ed25519.Ed25519PrivateKey.generate()
                if self.algorithm == EDDSA
                else ec.generate_private_key(ec.SECP256R1())
            ),
            user_handle=user_handle,
            sign_count=sign_count,
        )
        attested = (
            self.aaguid
            + len(credential.credential_id).to_bytes(2, "big")
            + credential.credential_id
            + credential.public_key
        )
        authenticator_data = self._authenticator_data(
            rp_id, flags, sign_count, attested, authenticator_extensions
        )
        client_data_json = _client_data(
            client_data_type, challenge, origin or f"https://{self.rp_id}", top_origin, cross_origin
        )
        statement = self._statement(
            attestation, credential, authenticator_data + hashlib.sha256(client_data_json).digest()
        )
        attestation_object = encode(
            {
                "fmt": "none" if attestation == "none" else "packed",
                "attStmt": statement,
                "authData": authenticator_data,
            }
        )
        if client_extension_results is None:
            client_extension_results = (
                {} if resident_key is None else {"credProps": {"rk": resident_key}}
            )
        document = _credential(
            raw_id if raw_id is not None else credential.credential_id,
            {
                "clientDataJSON": _b64(client_data_json),
                "attestationObject": _b64(attestation_object),
                "transports": list(transports),
                "publicKeyAlgorithm": self.algorithm,
            },
            client_extension_results,
        )
        return document, credential

    def get(
        self,
        credential: VirtualCredential,
        challenge: bytes,
        *,
        flags: Flags | None = None,
        sign_count: int | None = None,
        origin: str | None = None,
        top_origin: str | None = None,
        cross_origin: bool | None = None,
        rp_id: str | None = None,
        client_data_type: str = "webauthn.get",
        raw_id: bytes | None = None,
        user_handle: bytes | None = None,
        omit_user_handle: bool = False,
        signature: bytes | None = None,
        client_data_json: bytes | None = None,
        client_extension_results: dict[str, object] | None = None,
        authenticator_extensions: dict[str, object] | None = None,
    ) -> dict[str, object]:
        """Return the JSON a browser posts for a sign-in with ``credential``.

        The counter rises by one per assertion unless ``sign_count`` is given
        or the authenticator does not count; the user handle is the
        credential's unless another is given or it is left out. Client data
        JSON given as is replaces the one the switches would write, and is
        signed as given.
        """
        flags = flags or Flags()
        if sign_count is None:
            if self.counting:
                credential.sign_count += 1
            sign_count = credential.sign_count if self.counting else 0
        authenticator_data = self._authenticator_data(
            rp_id, flags, sign_count, None, authenticator_extensions
        )
        if client_data_json is None:
            client_data_json = _client_data(
                client_data_type,
                challenge,
                origin or f"https://{self.rp_id}",
                top_origin,
                cross_origin,
            )
        response: dict[str, object] = {
            "clientDataJSON": _b64(client_data_json),
            "authenticatorData": _b64(authenticator_data),
            "signature": _b64(
                signature
                if signature is not None
                else credential.sign(authenticator_data + hashlib.sha256(client_data_json).digest())
            ),
        }
        if not omit_user_handle:
            response["userHandle"] = _b64(
                user_handle if user_handle is not None else credential.user_handle
            )
        return _credential(
            raw_id if raw_id is not None else credential.credential_id,
            response,
            client_extension_results or {},
        )

    def _authenticator_data(
        self,
        rp_id: str | None,
        flags: Flags,
        sign_count: int,
        attested: bytes | None,
        extensions: dict[str, object] | None,
    ) -> bytes:
        """Return authenticator data for the RP id, the flags, the count and what it carries."""
        return (
            hashlib.sha256((rp_id or self.rp_id).encode()).digest()
            + bytes([flags.byte(attested=attested is not None, extended=extensions is not None)])
            + sign_count.to_bytes(4, "big")
            + (attested or b"")
            + (encode(extensions) if extensions is not None else b"")
        )

    def _statement(
        self,
        attestation: Literal["none", "self", "basic"],
        credential: VirtualCredential,
        signed: bytes,
    ) -> dict[str, object]:
        """Return the attestation statement of the kind asked, signed over ``signed``."""
        if attestation == "none":
            return {}
        if attestation == "self":
            return {"alg": self.algorithm, "sig": credential.sign(signed)}
        if self.certificate_authority is None:
            message = "A basic attestation needs a certificate authority."
            raise ValueError(message)
        certificate, key = self.certificate_authority.attestation_certificate(aaguid=self.aaguid)
        return {
            "alg": ES256,
            "sig": key.sign(signed, ec.ECDSA(hashes.SHA256())),
            "x5c": [certificate],
        }


def _client_data(
    client_data_type: str,
    challenge: bytes,
    origin: str,
    top_origin: str | None,
    cross_origin: bool | None,
) -> bytes:
    """Return the client data JSON a browser writes, compact."""
    document: dict[str, object] = {
        "type": client_data_type,
        "challenge": _b64(challenge),
        "origin": origin,
    }
    if cross_origin is None:
        cross_origin = True if top_origin is not None else None
    if cross_origin is not None:
        document["crossOrigin"] = cross_origin
    if top_origin is not None:
        document["topOrigin"] = top_origin
    return json.dumps(document, separators=(",", ":")).encode()


def _credential(
    raw_id: bytes, response: dict[str, object], client_extension_results: dict[str, object]
) -> dict[str, object]:
    """Return the credential JSON a browser's ``credential.toJSON()`` writes."""
    return {
        "id": _b64(raw_id),
        "rawId": _b64(raw_id),
        "type": "public-key",
        "response": response,
        "authenticatorAttachment": "platform",
        "clientExtensionResults": client_extension_results,
    }


def _b64(data: bytes) -> str:
    """Return ``data`` as unpadded base64url."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

"""python-fido2 behind one module: the only one in the package that imports it.

fido2 reads WebAuthn's binary formats — CBOR, COSE keys, the authenticator data,
the attestation statements of each format — and this module hands back what it
read as the package's own values, so a fido2 type never reaches a ceremony step,
a store or a caller. A new fido2 release is checked against this module alone.

It also closes what fido2 leaves open: fido2 reads the client data's members
without checking their types, and reads ``crossOrigin`` as anything truthy, so
the client data is read here first and each member checked; fido2 decodes
base64url leniently, so the challenge is matched against the strict alphabet
first. Every failure to read what a browser or an authenticator sent is the
generic :class:`~xtr_security_webauthn.exception.AuthenticatorResponseVerificationError`:
the input is untrusted, and the step that read it is what the log names.
"""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, cast
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from fido2 import cbor
from fido2.attestation.base import Attestation, InvalidAttestation
from fido2.attestation.base import AttestationType as Fido2AttestationType
from fido2.cose import ES256, CoseKey
from fido2.webauthn import AttestationObject as Fido2AttestationObject
from fido2.webauthn import AuthenticatorData as Fido2AuthenticatorData
from fido2.webauthn import CollectedClientData as Fido2CollectedClientData
from xtr_security_http.util import BASE64URL

from xtr_security_webauthn._cose_public_key import cose_public_key
from xtr_security_webauthn.attestation_object import AttestationObject
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.attested_credential_data import AttestedCredentialData
from xtr_security_webauthn.authenticator_data import AuthenticatorData
from xtr_security_webauthn.collected_client_data import CollectedClientData
from xtr_security_webauthn.exception.attestation_statement_error import AttestationStatementError
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.unsupported_feature_error import UnsupportedFeatureError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey

__all__ = [
    "ATTESTATION_FORMATS",
    "cose_es256_key",
    "public_key_algorithm",
    "read_attestation_object",
    "read_authenticator_data",
    "read_client_data",
    "verify_attestation",
    "verify_signature",
]

ATTESTATION_FORMATS: Final = frozenset({"none", "packed", "fido-u2f", "tpm", "apple"})
"""The attestation formats the package verifies; fido2 knows ``android-safetynet`` too,
which is refused, and has no verifier for ``android-key``."""

_FIDO_U2F: Final = "fido-u2f"
"""The format whose statement carries exactly one certificate."""

_ATTESTATION_TYPES: Mapping[Fido2AttestationType, AttestationType] = MappingProxyType(
    {
        Fido2AttestationType.NONE: AttestationType.NONE,
        Fido2AttestationType.BASIC: AttestationType.BASIC,
        Fido2AttestationType.SELF: AttestationType.SELF,
        Fido2AttestationType.ATT_CA: AttestationType.ATTESTATION_CA,
        Fido2AttestationType.ANON_CA: AttestationType.ANONYMIZATION_CA,
    }
)
"""Each attestation type fido2 names, mapped to the package's own, one to one: a type
fido2 adds later maps to nothing and refuses the registration."""


def read_client_data(client_data_json: bytes) -> CollectedClientData:
    """Return the client data the browser collected, every member checked first.

    Raises:
        AuthenticatorResponseVerificationError: When it is no JSON object, a
            member is missing or of the wrong type, or the challenge is not
            strict base64url.
    """
    members = _client_data_members(client_data_json)
    try:
        parsed = Fido2CollectedClientData(client_data_json)
    except Exception as error:
        # Untrusted bytes read by fido2: any failure is client data that does not parse.
        raise AuthenticatorResponseVerificationError("The client data does not parse.") from error
    return CollectedClientData(
        type=parsed.type,
        challenge=parsed.challenge,
        origin=parsed.origin,
        cross_origin=members.get("crossOrigin") is True,
        top_origin=parsed.top_origin,
    )


def read_authenticator_data(authenticator_data: bytes) -> AuthenticatorData:
    """Return the authenticator data an assertion carried.

    Raises:
        AuthenticatorResponseVerificationError: When it does not parse.
    """
    try:
        parsed = Fido2AuthenticatorData(authenticator_data)
    except Exception as error:
        # Untrusted bytes read by fido2: any failure is authenticator data that does not parse.
        raise AuthenticatorResponseVerificationError(
            "The authenticator data does not parse."
        ) from error
    return _authenticator_data(parsed)


def read_attestation_object(attestation_object: bytes) -> AttestationObject:
    """Return the attestation object a registration carried.

    Raises:
        AuthenticatorResponseVerificationError: When it does not parse.
    """
    parsed = _parsed_attestation_object(attestation_object)
    return AttestationObject(
        fmt=parsed.fmt, authenticator_data=_authenticator_data(parsed.auth_data)
    )


def verify_attestation(
    attestation_object: bytes, client_data_hash: bytes
) -> tuple[AttestationType, tuple[bytes, ...], int | None]:
    """Verify the attestation statement in its format; return its type, path and algorithm.

    The trust path is the statement's certificates, DER, leaf first; empty for
    ``none`` and self attestation. The algorithm is the COSE one the statement
    was signed with — only ``packed`` names it — or ``None``. Whether the path
    ends at a trusted anchor is not checked here.

    Raises:
        AuthenticatorResponseVerificationError: When the object does not parse.
        UnsupportedFeatureError: When the format is not one the package
            verifies, the statement uses a scheme fido2 does not implement, or
            the type fido2 reports maps to none of the package's.
        AttestationStatementError: When the statement does not verify, or a
            ``fido-u2f`` one carries other than one certificate.
    """
    parsed = _parsed_attestation_object(attestation_object)
    if parsed.fmt not in ATTESTATION_FORMATS:
        raise UnsupportedFeatureError(f"The attestation format {parsed.fmt!r} is not accepted.")
    if parsed.fmt == _FIDO_U2F and not _holds_one_certificate(parsed.att_stmt.get("x5c")):
        # fido2 checks the first certificate and hands the rest on as the
        # trust path; WebAuthn asks for exactly one (L3 8.6, step 2).
        raise AttestationStatementError("The 'fido-u2f' statement's x5c holds one certificate.")
    try:
        result = Attestation.for_type(parsed.fmt)().verify(
            parsed.att_stmt, parsed.auth_data, client_data_hash
        )
    except NotImplementedError as error:
        raise UnsupportedFeatureError(
            f"The {parsed.fmt!r} statement uses a scheme fido2 does not implement."
        ) from error
    except InvalidAttestation as error:
        raise AttestationStatementError(f"The {parsed.fmt!r} statement does not verify.") from error
    except Exception as error:
        # An untrusted statement read by fido2: any other failure is one that does not verify.
        raise AttestationStatementError(f"The {parsed.fmt!r} statement does not verify.") from error
    attestation_type = _ATTESTATION_TYPES.get(result.attestation_type)
    if attestation_type is None:
        raise UnsupportedFeatureError(
            f"The attestation type {result.attestation_type!r} has no name in the package."
        )
    trust_path = cast("list[object]", result.trust_path)
    if not all(isinstance(certificate, bytes) for certificate in trust_path):
        raise AttestationStatementError(f"The {parsed.fmt!r} statement's x5c holds no certificate.")
    return (
        attestation_type,
        tuple(cast("list[bytes]", trust_path)),
        _statement_algorithm(parsed.att_stmt),
    )


def _statement_algorithm(att_stmt: Mapping[str, object]) -> int | None:
    """Return the COSE algorithm the statement names, or ``None`` when it names none.

    Only ``packed`` names one, in ``alg``; a statement is untrusted input, so a
    value other than an integer names none.
    """
    algorithm = att_stmt.get("alg")
    if isinstance(algorithm, bool) or not isinstance(algorithm, int):
        return None
    return algorithm


def _holds_one_certificate(x5c: object) -> bool:
    """Tell whether a statement's ``x5c`` is a list of exactly one certificate's bytes."""
    if not isinstance(x5c, list):
        return False
    certificates = cast("list[object]", x5c)
    return len(certificates) == 1 and isinstance(certificates[0], bytes)


def verify_signature(public_key: bytes, signed_data: bytes, signature: bytes) -> bool:
    """Tell whether ``signature`` is the credential's over ``signed_data``.

    A signature that does not verify — and any malformed one: bad DER, a wrong
    length, a point off the curve — is ``False``, never an error, so every
    rejected signature takes one path.

    Raises:
        AuthenticatorResponseVerificationError: When the key does not parse or
            cannot check a signature at all: an algorithm fido2 does not
            implement, a key missing its parameters.
    """
    key = _cose_key(public_key)
    try:
        key.verify(signed_data, signature)
    except InvalidSignature, ValueError:
        return False
    except Exception as error:
        # A stored key fido2 cannot use is the generic refusal, never a server error.
        raise AuthenticatorResponseVerificationError(
            "The credential's public key cannot check a signature."
        ) from error
    return True


def public_key_algorithm(public_key: bytes) -> int:
    """Return the COSE algorithm a credential's public key names.

    Raises:
        AuthenticatorResponseVerificationError: When the key does not parse or
            names no integer algorithm.
    """
    algorithm = cast("Mapping[object, object]", _cose_key(public_key)).get(3)
    if isinstance(algorithm, bool) or not isinstance(algorithm, int):
        raise AuthenticatorResponseVerificationError("The public key names no algorithm.")
    return algorithm


def cose_es256_key(public_key: EllipticCurvePublicKey) -> bytes:
    """Return a P-256 public key as the CBOR-encoded COSE key a credential stores."""
    return cbor.encode(ES256.from_cryptography_key(public_key))


def _client_data_members(client_data_json: bytes) -> Mapping[str, object]:
    """Return the client data's members, each one the ceremony reads checked."""
    try:
        document = cast("object", json.loads(client_data_json))
    except (ValueError, RecursionError) as error:
        raise AuthenticatorResponseVerificationError("The client data is not JSON.") from error
    if not isinstance(document, dict):
        raise AuthenticatorResponseVerificationError("The client data is not a JSON object.")
    members = cast("dict[str, object]", document)
    challenge = members.get("challenge")
    if not isinstance(challenge, str) or BASE64URL.fullmatch(challenge) is None:
        raise AuthenticatorResponseVerificationError(
            "The client data's challenge is not base64url."
        )
    if not isinstance(members.get("type"), str) or not isinstance(members.get("origin"), str):
        raise AuthenticatorResponseVerificationError("The client data has no type or no origin.")
    if not isinstance(members.get("crossOrigin", False), bool):
        raise AuthenticatorResponseVerificationError("The client data's crossOrigin is no boolean.")
    if not isinstance(members.get("topOrigin", ""), str):
        raise AuthenticatorResponseVerificationError("The client data's topOrigin is not text.")
    return members


def _parsed_attestation_object(attestation_object: bytes) -> Fido2AttestationObject:
    """Return fido2's reading of an attestation object, its format checked to be text."""
    try:
        parsed = Fido2AttestationObject(attestation_object)
    except Exception as error:
        # Untrusted bytes read by fido2: any failure is an attestation object that does not parse.
        raise AuthenticatorResponseVerificationError(
            "The attestation object does not parse."
        ) from error
    if not isinstance(cast("object", parsed.fmt), str):
        raise AuthenticatorResponseVerificationError("The attestation format is not text.")
    return parsed


def _authenticator_data(parsed: Fido2AuthenticatorData) -> AuthenticatorData:
    """Return fido2's reading of authenticator data as the package's own value.

    A credential it attests has its key built first, as its algorithm's key:
    fido2 reads a COSE key by its algorithm alone, and builds nothing until a
    signature is checked against it.

    Raises:
        AuthenticatorResponseVerificationError: When the attested key is no
            valid key of its algorithm.
    """
    credential = parsed.credential_data
    if credential is not None:
        _ = cose_public_key(cast("Mapping[object, object]", credential.public_key))
    return AuthenticatorData(
        rp_id_hash=bytes(parsed.rp_id_hash),
        user_present=parsed.is_user_present(),
        user_verified=parsed.is_user_verified(),
        backup_eligible=parsed.is_backup_eligible(),
        backup_state=parsed.is_backed_up(),
        sign_count=parsed.counter,
        attested_credential_data=(
            None
            if credential is None
            else AttestedCredentialData(
                aaguid=UUID(bytes=bytes(credential.aaguid)),
                credential_id=bytes(credential.credential_id),
                public_key=cbor.encode(credential.public_key),
            )
        ),
        extensions=_extensions(cast("object", parsed.extensions)),
    )


def _extensions(extensions: object) -> Mapping[str, object] | None:
    """Return the authenticator extensions' outputs by name, refusing a map keyed otherwise."""
    if extensions is None:
        return None
    if not isinstance(extensions, dict):
        raise AuthenticatorResponseVerificationError("The authenticator extensions are no map.")
    outputs = cast("dict[object, object]", extensions)
    if not all(isinstance(name, str) for name in outputs):
        raise AuthenticatorResponseVerificationError("An authenticator extension has no name.")
    return MappingProxyType(cast("dict[str, object]", outputs))


def _cose_key(public_key: bytes) -> CoseKey:
    """Return fido2's reading of a CBOR-encoded COSE key, nothing following it."""
    try:
        decoded, rest = cast("tuple[object, bytes]", cbor.decode_from(public_key))
        key = None if rest else CoseKey.parse(cast("Mapping[int, object]", decoded))
    except Exception as error:
        # A stored or sent key read by fido2: any failure is a key that does not parse.
        raise AuthenticatorResponseVerificationError("The public key is not a COSE key.") from error
    if key is None:
        raise AuthenticatorResponseVerificationError("The public key has bytes after it.")
    return key

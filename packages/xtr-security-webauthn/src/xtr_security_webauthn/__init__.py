"""Passkeys and security keys for xtr security.

A passkey is a key pair a user's device or password manager holds for one site.
The package runs the two ceremonies of the W3C WebAuthn recommendation over it:
registering a passkey for a signed-in user, and signing in with one.

What a ceremony hands the browser are its options —
:class:`PublicKeyCredentialCreationOptions` for a registration,
:class:`PublicKeyCredentialRequestOptions` for a sign-in — built of
:class:`PublicKeyCredentialRpEntity`, :class:`PublicKeyCredentialUserEntity`,
:class:`PublicKeyCredentialParameters`, :class:`PublicKeyCredentialDescriptor`,
:class:`AuthenticatorSelectionCriteria` and :class:`AuthenticationExtensions`, and
written as WebAuthn's JSON. What the browser answers is a
:class:`PublicKeyCredential`, read by a :class:`PublicKeyCredentialLoader`,
carrying an :class:`AuthenticatorAttestationResponse` or an
:class:`AuthenticatorAssertionResponse`, whose binary members read as a
:class:`CollectedClientData`, an :class:`AuthenticatorData` — the new credential
in it an :class:`AttestedCredentialData` — and an :class:`AttestationObject`.
The enumerations name WebAuthn's own
values: :class:`UserVerificationRequirement`, :class:`ResidentKeyRequirement`,
:class:`AuthenticatorAttachment`, :class:`AttestationConveyancePreference`,
:class:`AuthenticatorTransport`, :class:`PublicKeyCredentialHint` and
:class:`AttestationType`. The errors live in :mod:`xtr_security_webauthn.exception`.

An :class:`AuthenticatorAttestationResponseValidator` checks a registration's
response and makes the record of it; an
:class:`AuthenticatorAssertionResponseValidator` checks a sign-in's against the
stored record and answers an :class:`AssertionResult`. Both announce what they
found, with the events of :mod:`xtr_security_webauthn.event`.

Each step of the two ceremonies is a class of its own, in
:mod:`xtr_security_webauthn.ceremony_step`, with the attestation formats in
:mod:`xtr_security_webauthn.attestation_statement`, the signature counter's check
in :mod:`xtr_security_webauthn.counter` and the extension outputs' in
:mod:`xtr_security_webauthn.extension`; a registered passkey is kept as the
record :mod:`xtr_security_webauthn.model` describes.

Records and the users they sign in are kept by the repositories of
:mod:`xtr_security_webauthn.repository` — in this process, or in a database
through the mapping of :mod:`xtr_security_webauthn.persistence` — each write a
ceremony depends on one conditional statement. A :class:`UserEntityGenerator`
makes the entity of a user registering a first passkey, and
:mod:`xtr_security_webauthn.service` forgets every passkey of a user at once.
The options a ceremony issued wait for its response in
:mod:`xtr_security_webauthn.options_storage`.

The options themselves are made from named profiles by the factories of
:mod:`xtr_security_webauthn.options`; a :class:`CurrentUserEntityGuesser` finds
the entity a signed-in user registers under — a user class implementing
:class:`WebauthnDisplayNameInterface` or :class:`WebauthnNameInterface` names itself to
it — and a username-first sign-in
offers a username holding no passkey the decoys of
:mod:`xtr_security_webauthn.fake_credential`.

A signed-in user registers, lists, renames and removes passkeys through the
services of :mod:`xtr_security_webauthn.enrollment`, served by the routes of
:mod:`xtr_security_webauthn.routing`. Before a user's last passkey goes, an
:class:`AlternativeSignInCheckerInterface` — by default a
:class:`PasswordAlternativeSignInChecker` — tells whether they have another way
in; an :class:`AaguidNameProviderInterface` of the application's names the
authenticator models the list shows.

CBOR, COSE keys and the attestation formats are read by python-fido2 behind one
private module; everything the package hands out is its own typed value.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .aaguid_name_provider_interface import AaguidNameProviderInterface
from .alternative_sign_in_checker_interface import AlternativeSignInCheckerInterface
from .assertion_result import AssertionResult
from .attestation_conveyance_preference import AttestationConveyancePreference
from .attestation_object import AttestationObject
from .attestation_type import AttestationType
from .attested_credential_data import AttestedCredentialData
from .authentication_extensions import AuthenticationExtensions
from .authenticator_assertion_response import AuthenticatorAssertionResponse
from .authenticator_assertion_response_validator import AuthenticatorAssertionResponseValidator
from .authenticator_attachment import AuthenticatorAttachment
from .authenticator_attestation_response import AuthenticatorAttestationResponse
from .authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from .authenticator_data import AuthenticatorData
from .authenticator_selection_criteria import AuthenticatorSelectionCriteria
from .authenticator_transport import AuthenticatorTransport
from .collected_client_data import CollectedClientData
from .current_user_entity_guesser import CurrentUserEntityGuesser
from .password_alternative_sign_in_checker import PasswordAlternativeSignInChecker
from .public_key_credential import PublicKeyCredential
from .public_key_credential_creation_options import PublicKeyCredentialCreationOptions
from .public_key_credential_descriptor import PublicKeyCredentialDescriptor
from .public_key_credential_hint import PublicKeyCredentialHint
from .public_key_credential_loader import PublicKeyCredentialLoader
from .public_key_credential_parameters import PublicKeyCredentialParameters
from .public_key_credential_request_options import PublicKeyCredentialRequestOptions
from .public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from .public_key_credential_user_entity import PublicKeyCredentialUserEntity
from .resident_key_requirement import ResidentKeyRequirement
from .user_entity_generator import UserEntityGenerator
from .user_entity_generator_interface import UserEntityGeneratorInterface
from .user_entity_guesser_interface import UserEntityGuesserInterface
from .user_verification_requirement import UserVerificationRequirement
from .webauthn_display_name_interface import WebauthnDisplayNameInterface
from .webauthn_name_interface import WebauthnNameInterface

__all__ = [
    "AaguidNameProviderInterface",
    "AlternativeSignInCheckerInterface",
    "AssertionResult",
    "AttestationConveyancePreference",
    "AttestationObject",
    "AttestationType",
    "AttestedCredentialData",
    "AuthenticationExtensions",
    "AuthenticatorAssertionResponse",
    "AuthenticatorAssertionResponseValidator",
    "AuthenticatorAttachment",
    "AuthenticatorAttestationResponse",
    "AuthenticatorAttestationResponseValidator",
    "AuthenticatorData",
    "AuthenticatorSelectionCriteria",
    "AuthenticatorTransport",
    "CollectedClientData",
    "CurrentUserEntityGuesser",
    "PasswordAlternativeSignInChecker",
    "PublicKeyCredential",
    "PublicKeyCredentialCreationOptions",
    "PublicKeyCredentialDescriptor",
    "PublicKeyCredentialHint",
    "PublicKeyCredentialLoader",
    "PublicKeyCredentialParameters",
    "PublicKeyCredentialRequestOptions",
    "PublicKeyCredentialRpEntity",
    "PublicKeyCredentialUserEntity",
    "ResidentKeyRequirement",
    "UserEntityGenerator",
    "UserEntityGeneratorInterface",
    "UserEntityGuesserInterface",
    "UserVerificationRequirement",
    "WebauthnDisplayNameInterface",
    "WebauthnNameInterface",
    "__version__",
]

try:
    __version__ = version("xtr-security-webauthn")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree with no installed metadata to read; having no
    # version is better than refusing to import.
    __version__ = "0+unknown"

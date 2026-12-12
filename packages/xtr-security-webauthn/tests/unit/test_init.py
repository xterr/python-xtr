"""The package's public names, all importable from its root."""

from __future__ import annotations

import xtr_security_webauthn


def test_every_exported_name_is_importable() -> None:
    exported = xtr_security_webauthn.__all__

    missing = [name for name in exported if not hasattr(xtr_security_webauthn, name)]

    assert missing == []


def test_what_it_exports_is_sorted() -> None:
    assert list(xtr_security_webauthn.__all__) == sorted(xtr_security_webauthn.__all__)


def test_it_exports_the_value_objects() -> None:
    assert {
        "AssertionResult",
        "AttestationObject",
        "AttestationType",
        "AttestedCredentialData",
        "AuthenticatorAssertionResponse",
        "AuthenticatorAssertionResponseValidator",
        "AuthenticatorAttestationResponse",
        "AuthenticatorAttestationResponseValidator",
        "AuthenticatorData",
        "CollectedClientData",
        "PublicKeyCredential",
        "PublicKeyCredentialCreationOptions",
        "PublicKeyCredentialLoader",
        "PublicKeyCredentialRequestOptions",
        "PublicKeyCredentialUserEntity",
    } <= set(xtr_security_webauthn.__all__)


def test_it_exports_what_makes_a_users_entity() -> None:
    assert {
        "CurrentUserEntityGuesser",
        "UserEntityGenerator",
        "UserEntityGeneratorInterface",
        "UserEntityGuesserInterface",
        "WebauthnDisplayNameInterface",
        "WebauthnNameInterface",
    } <= set(xtr_security_webauthn.__all__)


def test_it_has_a_version() -> None:
    assert xtr_security_webauthn.__version__


def test_it_exports_what_an_application_replaces_around_the_passkey_list() -> None:
    assert {
        "AaguidNameProviderInterface",
        "AlternativeSignInCheckerInterface",
        "PasswordAlternativeSignInChecker",
    } <= set(xtr_security_webauthn.__all__)

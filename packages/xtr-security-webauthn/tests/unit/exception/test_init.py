"""Every error the package raises is a WebAuthn error, and the subpackage exports them all."""

from __future__ import annotations

import xtr_security_webauthn.exception as exception_package
from xtr_security_webauthn.exception import (
    AttestationStatementError,
    AuthenticatorResponseVerificationError,
    CounterError,
    CredentialAlreadyRegisteredError,
    InvalidConfigurationError,
    InvalidDataError,
    InvalidUserHandleError,
    RegistrationConflictError,
    UnknownCredentialError,
    UnsupportedFeatureError,
    WebauthnError,
)

_ERRORS: tuple[type[Exception], ...] = (
    AttestationStatementError,
    AuthenticatorResponseVerificationError,
    CounterError,
    CredentialAlreadyRegisteredError,
    InvalidConfigurationError,
    InvalidDataError,
    InvalidUserHandleError,
    RegistrationConflictError,
    UnknownCredentialError,
    UnsupportedFeatureError,
    WebauthnError,
)


def test_it_exports_every_error_and_nothing_else() -> None:
    assert sorted(error.__name__ for error in _ERRORS) == sorted(exception_package.__all__)


def test_every_error_is_a_webauthn_error() -> None:
    strays = [error.__name__ for error in _ERRORS if not issubclass(error, WebauthnError)]

    assert strays == []


def test_what_it_exports_is_sorted() -> None:
    assert list(exception_package.__all__) == sorted(exception_package.__all__)

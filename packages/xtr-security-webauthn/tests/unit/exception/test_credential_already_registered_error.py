"""A credential id some user registered already."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_webauthn.exception.credential_already_registered_error import (
    CredentialAlreadyRegisteredError,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(CredentialAlreadyRegisteredError, WebauthnError)


def test_it_is_no_authentication_error() -> None:
    assert not issubclass(CredentialAlreadyRegisteredError, AuthenticationError)

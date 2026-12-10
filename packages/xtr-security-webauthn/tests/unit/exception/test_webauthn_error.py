"""The base of every error the passkey package raises."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError, SecurityError

from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_security_error() -> None:
    assert issubclass(WebauthnError, SecurityError)


def test_it_is_no_authentication_error_of_its_own() -> None:
    assert not issubclass(WebauthnError, AuthenticationError)

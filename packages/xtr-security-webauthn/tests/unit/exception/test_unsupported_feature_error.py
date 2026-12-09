"""Something WebAuthn allows that this package does not accept."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_webauthn.exception.unsupported_feature_error import UnsupportedFeatureError
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(UnsupportedFeatureError, WebauthnError)


def test_it_is_no_authentication_error() -> None:
    assert not issubclass(UnsupportedFeatureError, AuthenticationError)

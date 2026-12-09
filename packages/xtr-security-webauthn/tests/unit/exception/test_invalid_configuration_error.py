"""A setting the package needs, missing or unusable."""

from __future__ import annotations

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(InvalidConfigurationError, WebauthnError)


def test_it_is_a_value_error_as_a_configuration_it_cannot_read_is() -> None:
    assert issubclass(InvalidConfigurationError, ValueError)

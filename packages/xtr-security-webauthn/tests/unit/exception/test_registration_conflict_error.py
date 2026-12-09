"""A first registration of a user, lost to another one made at the same time."""

from __future__ import annotations

from xtr_security_core.exception import AuthenticationError

from xtr_security_webauthn.exception.registration_conflict_error import (
    RegistrationConflictError,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError


def test_it_is_a_webauthn_error() -> None:
    assert issubclass(RegistrationConflictError, WebauthnError)


def test_it_is_no_authentication_error() -> None:
    assert not issubclass(RegistrationConflictError, AuthenticationError)

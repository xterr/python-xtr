"""A ceremony run in a cross-origin frame is refused unless its top origin is accepted."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
from xtr_security_webauthn.ceremony_step.check_top_origin import CheckTopOrigin
from xtr_security_webauthn.ceremony_step.host_top_origin_validator import HostTopOriginValidator
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError

_TOP = "https://top.test"


def _context(*, top_origin: str | None = None, cross_origin: bool | None = None) -> CeremonyContext:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, top_origin=top_origin, cross_origin=cross_origin
    )
    return creation_context(document)


def test_a_same_origin_ceremony_passes_without_a_validator() -> None:
    CheckTopOrigin().process(_context())


def test_an_accepted_top_origin_passes() -> None:
    CheckTopOrigin(HostTopOriginValidator(_TOP)).process(_context(top_origin=_TOP))


def test_a_top_origin_without_a_validator_is_refused() -> None:
    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckTopOrigin().process(_context(top_origin=_TOP))


def test_a_top_origin_the_validator_refuses_is_refused() -> None:
    validator = HostTopOriginValidator(_TOP)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckTopOrigin(validator).process(_context(top_origin="https://evil.test"))


def test_a_top_origin_of_a_ceremony_not_cross_origin_is_refused() -> None:
    validator = HostTopOriginValidator(_TOP)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckTopOrigin(validator).process(_context(top_origin=_TOP, cross_origin=False))


def test_a_cross_origin_ceremony_naming_no_top_origin_is_refused() -> None:
    validator = HostTopOriginValidator(_TOP)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckTopOrigin(validator).process(_context(cross_origin=True))

"""A ceremony's steps, run in order over the response read once."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_options,
    record_of,
    request_options,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
from xtr_security_webauthn.ceremony_step.ceremony_step_manager import CeremonyStepManager
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential


class _Recorder:
    def __init__(self, name: str, seen: list[str], *, refuse: bool = False) -> None:
        self.name: str = name
        self.seen: list[str] = seen
        self.refuse: bool = refuse

    def process(self, context: CeremonyContext) -> None:
        del context
        self.seen.append(self.name)
        if self.refuse:
            raise AuthenticatorResponseVerificationError(self.name)


def _registration() -> PublicKeyCredential:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    return PublicKeyCredential.from_json(document)


def test_it_runs_every_step_in_order_and_returns_the_context() -> None:
    seen: list[str] = []
    manager = CeremonyStepManager((_Recorder("first", seen), _Recorder("second", seen)))

    context = manager.check(_registration(), creation_options())

    assert seen == ["first", "second"]
    assert isinstance(context, CeremonyContext)


def test_a_refusing_step_stops_the_ones_after_it() -> None:
    seen: list[str] = []
    manager = CeremonyStepManager(
        (_Recorder("first", seen, refuse=True), _Recorder("second", seen))
    )

    with pytest.raises(AuthenticatorResponseVerificationError, match="first"):
        _ = manager.check(_registration(), creation_options())

    assert seen == ["first"]


def test_it_hands_its_steps_out_in_order() -> None:
    first, second = _Recorder("first", []), _Recorder("second", [])

    assert CeremonyStepManager((first, second)).steps == (first, second)


def test_the_configured_origins_reach_the_context() -> None:
    manager = CeremonyStepManager((), allowed_origins=("https://a.test",), allow_subdomains=True)

    context = manager.check(_registration(), creation_options())

    assert context.allowed_origins == ("https://a.test",)
    assert context.allow_subdomains


def test_a_registration_answered_with_an_assertion_is_refused_before_any_step() -> None:
    seen: list[str] = []
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    assertion = PublicKeyCredential.from_json(authenticator.get(credential, CHALLENGE))

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = CeremonyStepManager((_Recorder("step", seen),)).check(assertion, creation_options())

    assert seen == []


def test_a_sign_in_answered_with_an_attestation_is_refused_before_any_step() -> None:
    seen: list[str] = []
    _, credential = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = CeremonyStepManager((_Recorder("step", seen),)).check(
            _registration(), request_options(), record=record_of(credential)
        )

    assert seen == []


def test_client_data_that_does_not_parse_is_refused_before_any_step() -> None:
    seen: list[str] = []
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, client_data_json=b"not json")

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = CeremonyStepManager((_Recorder("step", seen),)).check(
            PublicKeyCredential.from_json(document), request_options(), record=record_of(credential)
        )

    assert seen == []

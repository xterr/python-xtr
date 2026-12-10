"""The extension outputs are checked, and a registration records whether its key is discoverable."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_context,
    record_of,
    request_context,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.ceremony_step.check_extensions import CheckExtensions
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError

if TYPE_CHECKING:
    from collections.abc import Mapping


class _Checker:
    def __init__(self, *, refuse: bool = False) -> None:
        self.refuse: bool = refuse
        self.calls: list[tuple[object, object, object]] = []

    def check(
        self,
        inputs: AuthenticationExtensions,
        client_outputs: AuthenticationExtensions,
        authenticator_outputs: Mapping[str, object] | None,
    ) -> None:
        self.calls.append((inputs, client_outputs, authenticator_outputs))
        if self.refuse:
            raise AuthenticatorResponseVerificationError("refused")


@pytest.mark.parametrize("resident_key", [True, False])
def test_a_registration_records_what_cred_props_reported(resident_key: bool) -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, resident_key=resident_key)
    context = creation_context(document)

    CheckExtensions().process(context)

    assert context.discoverable is resident_key


@pytest.mark.parametrize(
    "results",
    [{}, {"credProps": {"rk": "yes"}}, {"credProps": True}, {"credProps": {}}],
)
def test_a_registration_that_reported_nothing_usable_records_none(
    results: dict[str, object],
) -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, client_extension_results=results
    )
    context = creation_context(document)

    CheckExtensions().process(context)

    assert context.discoverable is None


def test_every_checker_is_handed_the_inputs_and_both_outputs() -> None:
    checker = _Checker()
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, authenticator_extensions={"credProtect": 2}
    )
    context = creation_context(document)

    CheckExtensions((checker,)).process(context)

    ((inputs, client_outputs, authenticator_outputs),) = checker.calls
    assert inputs == AuthenticationExtensions()
    assert client_outputs == AuthenticationExtensions({"credProps": {"rk": True}})
    assert authenticator_outputs == {"credProtect": 2}


def test_a_refusing_checker_refuses_the_ceremony() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckExtensions((_Checker(refuse=True),)).process(context)


def test_a_sign_in_records_nothing_about_discoverability() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(
        credential, CHALLENGE, client_extension_results={"credProps": {"rk": True}}
    )
    context = request_context(document, record_of(credential))

    CheckExtensions().process(context)

    assert context.discoverable is None

"""What makes the decoy credentials a username-first sign-in offers for a user holding none."""

from __future__ import annotations

from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)


def test_the_shipped_generator_satisfies_it() -> None:
    assert isinstance(SimpleFakeCredentialGenerator(None), FakeCredentialGeneratorInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), FakeCredentialGeneratorInterface)

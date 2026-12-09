"""A sign-in's options, made from a named profile and announced."""

from __future__ import annotations

import pytest

from tests.support.announcements import Announcements
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.event import PublicKeyCredentialRequestOptionsCreatedEvent
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
)
from xtr_security_webauthn.options.request_profile_config import RequestProfileConfig
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

pytestmark = pytest.mark.anyio

_ALLOWED = PublicKeyCredentialDescriptor(id=b"\x0a" * 16, transports=(AuthenticatorTransport.USB,))
_STRICT = RequestProfileConfig(
    challenge_length=24,
    timeout=60_000,
    user_verification=UserVerificationRequirement.REQUIRED,
    hints=(PublicKeyCredentialHint.CLIENT_DEVICE,),
)


def _factory(announcements: Announcements) -> PublicKeyCredentialRequestOptionsFactory:
    return PublicKeyCredentialRequestOptionsFactory(
        "example.com",
        announcements.dispatcher,
        {"default": RequestProfileConfig(), "strict": _STRICT},
    )


async def test_the_default_profile_asks_any_passkey_of_the_relying_party() -> None:
    options = await _factory(Announcements()).create("default")

    assert len(options.challenge) == 32
    assert options.timeout == 300_000
    assert options.rp_id == "example.com"
    assert options.allow_credentials == ()
    assert options.user_verification is UserVerificationRequirement.PREFERRED
    assert options.hints == ()


async def test_a_named_profile_decides_every_option_it_holds() -> None:
    options = await _factory(Announcements()).create("strict")

    assert len(options.challenge) == 24
    assert options.timeout == 60_000
    assert options.user_verification is UserVerificationRequirement.REQUIRED


async def test_the_hints_the_timeout_and_the_relying_party_are_written_to_the_json() -> None:
    document = (await _factory(Announcements()).create("strict")).to_json()

    assert document["hints"] == ["client-device"]
    assert document["timeout"] == 60_000
    assert document["rpId"] == "example.com"


async def test_the_passkeys_a_username_first_sign_in_offers_are_allowed() -> None:
    options = await _factory(Announcements()).create("default", allow_credentials=[_ALLOWED])

    assert options.allow_credentials == (_ALLOWED,)


async def test_a_firewall_may_ask_another_user_verification_than_its_profile() -> None:
    announcements = Announcements(PublicKeyCredentialRequestOptionsCreatedEvent)

    options = await _factory(announcements).create(
        "default", user_verification=UserVerificationRequirement.REQUIRED
    )

    assert options.user_verification is UserVerificationRequirement.REQUIRED
    (event,) = announcements.events
    assert isinstance(event, PublicKeyCredentialRequestOptionsCreatedEvent)
    assert event.get_options() is options


async def test_every_options_carry_a_challenge_of_their_own() -> None:
    factory = _factory(Announcements())

    challenges = {(await factory.create("default")).challenge for _ in range(8)}

    assert len(challenges) == 8


async def test_the_options_made_are_announced() -> None:
    announcements = Announcements(PublicKeyCredentialRequestOptionsCreatedEvent)

    options = await _factory(announcements).create("default")

    (event,) = announcements.events
    assert isinstance(event, PublicKeyCredentialRequestOptionsCreatedEvent)
    assert event.get_options() is options


async def test_a_profile_not_configured_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match='"missing"'):
        _ = await _factory(Announcements()).create("missing")


async def test_with_no_profile_given_the_default_one_is_there() -> None:
    factory = PublicKeyCredentialRequestOptionsFactory("example.com", Announcements().dispatcher)

    assert (await factory.create("default")).timeout == 300_000
    with pytest.raises(InvalidConfigurationError):
        _ = await factory.create("strict")

"""A registration's options, made from a named profile and announced."""

from __future__ import annotations

import pytest

from tests.support.announcements import Announcements
from xtr_security_webauthn.attestation_conveyance_preference import AttestationConveyancePreference
from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment
from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.event import PublicKeyCredentialCreationOptionsCreatedEvent
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options.creation_profile_config import CreationProfileConfig
from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

pytestmark = pytest.mark.anyio

_RP = PublicKeyCredentialRpEntity(id="example.com", name="Example")
_USER = PublicKeyCredentialUserEntity(id=b"\x01" * 32, name="ada", display_name="Ada")
_KEPT = PublicKeyCredentialDescriptor(id=b"\x0a" * 16, transports=(AuthenticatorTransport.USB,))
_STRICT = CreationProfileConfig(
    challenge_length=48,
    timeout=120_000,
    resident_key=ResidentKeyRequirement.PREFERRED,
    user_verification=UserVerificationRequirement.REQUIRED,
    attestation=AttestationConveyancePreference.DIRECT,
    algorithms=(-7,),
    authenticator_attachment=AuthenticatorAttachment.CROSS_PLATFORM,
    hints=(PublicKeyCredentialHint.SECURITY_KEY, PublicKeyCredentialHint.HYBRID),
)


def _factory(announcements: Announcements) -> PublicKeyCredentialCreationOptionsFactory:
    return PublicKeyCredentialCreationOptionsFactory(
        _RP, announcements.dispatcher, {"default": CreationProfileConfig(), "strict": _STRICT}
    )


async def test_the_default_profile_asks_for_a_passkey_of_the_user() -> None:
    options = await _factory(Announcements()).create("default", _USER)

    assert options.rp == _RP
    assert options.user == _USER
    assert len(options.challenge) == 32
    assert options.timeout == 300_000
    assert options.pub_key_cred_params == tuple(
        PublicKeyCredentialParameters(alg=alg) for alg in (-8, -7, -257)
    )
    assert options.authenticator_selection == AuthenticatorSelectionCriteria(
        resident_key=ResidentKeyRequirement.REQUIRED,
        user_verification=UserVerificationRequirement.PREFERRED,
    )
    assert options.attestation is AttestationConveyancePreference.NONE
    assert options.exclude_credentials == ()
    assert options.hints == ()


async def test_whether_the_passkey_is_discoverable_is_always_asked() -> None:
    options = await _factory(Announcements()).create("strict", _USER)

    assert options.extensions.values == {"credProps": True}


async def test_a_named_profile_decides_every_option_it_holds() -> None:
    options = await _factory(Announcements()).create("strict", _USER)

    assert len(options.challenge) == 48
    assert options.timeout == 120_000
    assert options.pub_key_cred_params == (PublicKeyCredentialParameters(alg=-7),)
    assert options.authenticator_selection == AuthenticatorSelectionCriteria(
        authenticator_attachment=AuthenticatorAttachment.CROSS_PLATFORM,
        resident_key=ResidentKeyRequirement.PREFERRED,
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    assert options.attestation is AttestationConveyancePreference.DIRECT


async def test_the_hints_and_the_timeout_are_written_to_the_options_json() -> None:
    document = (await _factory(Announcements()).create("strict", _USER)).to_json()

    assert document["hints"] == ["security-key", "hybrid"]
    assert document["timeout"] == 120_000


async def test_the_passkeys_the_user_holds_are_excluded() -> None:
    options = await _factory(Announcements()).create("default", _USER, exclude_credentials=[_KEPT])

    assert options.exclude_credentials == (_KEPT,)


async def test_every_options_carry_a_challenge_of_their_own() -> None:
    factory = _factory(Announcements())

    challenges = {(await factory.create("default", _USER)).challenge for _ in range(8)}

    assert len(challenges) == 8


async def test_the_options_made_are_announced() -> None:
    announcements = Announcements(PublicKeyCredentialCreationOptionsCreatedEvent)

    options = await _factory(announcements).create("default", _USER)

    (event,) = announcements.events
    assert isinstance(event, PublicKeyCredentialCreationOptionsCreatedEvent)
    assert event.get_options() is options


async def test_a_profile_not_configured_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match='"missing"'):
        _ = await _factory(Announcements()).create("missing", _USER)


async def test_with_no_profile_given_the_default_one_is_there() -> None:
    factory = PublicKeyCredentialCreationOptionsFactory(_RP, Announcements().dispatcher)

    assert (await factory.create("default", _USER)).timeout == 300_000
    with pytest.raises(InvalidConfigurationError):
        _ = await factory.create("strict", _USER)

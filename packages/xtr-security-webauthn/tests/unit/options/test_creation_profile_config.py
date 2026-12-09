"""How a registration's options are made: one named profile."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.attestation_conveyance_preference import AttestationConveyancePreference
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options.creation_profile_config import CreationProfileConfig
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement


def test_the_default_asks_for_a_passkey_without_attestation_for_five_minutes() -> None:
    profile = CreationProfileConfig()

    assert profile.challenge_length == 32
    assert profile.timeout == 300_000
    assert profile.resident_key is ResidentKeyRequirement.REQUIRED
    assert profile.user_verification is UserVerificationRequirement.PREFERRED
    assert profile.attestation is AttestationConveyancePreference.NONE
    assert profile.algorithms == (-8, -7, -257)
    assert profile.authenticator_attachment is None
    assert profile.hints == ()


def test_hints_are_kept_in_order() -> None:
    hints = (PublicKeyCredentialHint.SECURITY_KEY, PublicKeyCredentialHint.HYBRID)

    assert CreationProfileConfig(hints=hints).hints == hints


def test_a_challenge_shorter_than_sixteen_bytes_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"challenge_length"'):
        _ = CreationProfileConfig(challenge_length=15)


@pytest.mark.parametrize("timeout", [29_999, 600_001])
def test_a_timeout_outside_half_a_minute_to_ten_minutes_is_refused(timeout: int) -> None:
    with pytest.raises(InvalidConfigurationError, match='"timeout"'):
        _ = CreationProfileConfig(timeout=timeout)


def test_a_profile_offering_no_algorithm_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match='"algorithms"'):
        _ = CreationProfileConfig(algorithms=())


@pytest.mark.parametrize("algorithm", [-65535, -999], ids=["rsa-sha1", "unknown"])
def test_a_profile_offering_an_algorithm_no_key_is_built_for_is_refused_naming_it(
    algorithm: int,
) -> None:
    with pytest.raises(InvalidConfigurationError, match=rf'"algorithms" .*{algorithm}'):
        _ = CreationProfileConfig(algorithms=(-7, algorithm))

"""How a sign-in's options are made: one named profile."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options.request_profile_config import RequestProfileConfig
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement


def test_the_default_prefers_user_verification_for_five_minutes() -> None:
    profile = RequestProfileConfig()

    assert profile.challenge_length == 32
    assert profile.timeout == 300_000
    assert profile.user_verification is UserVerificationRequirement.PREFERRED
    assert profile.hints == ()


def test_hints_are_kept_in_order() -> None:
    hints = (PublicKeyCredentialHint.CLIENT_DEVICE,)

    assert RequestProfileConfig(hints=hints).hints == hints


def test_a_challenge_shorter_than_sixteen_bytes_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"challenge_length"'):
        _ = RequestProfileConfig(challenge_length=8)


@pytest.mark.parametrize("timeout", [29_999, 600_001])
def test_a_timeout_outside_half_a_minute_to_ten_minutes_is_refused(timeout: int) -> None:
    with pytest.raises(InvalidConfigurationError, match='"timeout"'):
        _ = RequestProfileConfig(timeout=timeout)

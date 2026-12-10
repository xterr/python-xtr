"""The settings every profile shares, refused the same way."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options._profile_checks import refuse_an_unusable_profile


def test_a_usable_profile_passes() -> None:
    refuse_an_unusable_profile("request", 16, 30_000)


def test_a_short_challenge_is_refused_naming_the_ceremony_and_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"challenge_length" of a request profile'):
        refuse_an_unusable_profile("request", 15, 30_000)


def test_a_timeout_out_of_range_is_refused_naming_the_ceremony_and_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"timeout" of a creation profile'):
        refuse_an_unusable_profile("creation", 32, 600_001)

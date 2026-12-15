from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import ValidatePdfBuilder
from xtr_gotenberg.bundle import ValidatePdfOptionsConfig
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_validate_builder() -> None:
    assert ValidatePdfOptionsConfig.builder_class is ValidatePdfBuilder


def test_one_profile_is_taken() -> None:
    profiles = (RemediationProfile.PDF_A_2B,)

    assert ValidatePdfOptionsConfig(profile=profiles).profile == profiles


def test_three_profiles_are_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"profile .* must be one profile"):
        _ = ValidatePdfOptionsConfig(
            profile=(
                RemediationProfile.PDF_A_3B,
                RemediationProfile.PDF_UA_1,
                RemediationProfile.PDF_UA_2,
            )
        )

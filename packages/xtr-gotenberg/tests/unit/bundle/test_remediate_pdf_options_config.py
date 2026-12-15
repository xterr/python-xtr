from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import RemediatePdfBuilder
from xtr_gotenberg.bundle import RemediatePdfOptionsConfig
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_remediate_builder() -> None:
    assert RemediatePdfOptionsConfig.builder_class is RemediatePdfBuilder


def test_a_profile_pair_a_pdf_can_conform_to_is_taken() -> None:
    profiles = (RemediationProfile.FACTUR_X, RemediationProfile.PDF_UA_1)

    assert RemediatePdfOptionsConfig(profile=profiles).profile == profiles


def test_profiles_no_pdf_can_conform_to_together_are_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"profile .* must be one profile"):
        _ = RemediatePdfOptionsConfig(
            profile=(RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1)
        )

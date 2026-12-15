from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import RemediationProfile


@pytest.mark.parametrize("profile", list(RemediationProfile))
def test_a_profile_is_sent_as_the_value_gotenberg_reads(profile: RemediationProfile) -> None:
    assert f"{profile}" == profile.value


@pytest.mark.parametrize(
    ("value", "profile"),
    [
        ("PDF/A-2u", RemediationProfile.PDF_A_2U),
        ("PDF/UA-2", RemediationProfile.PDF_UA_2),
        ("Factur-X", RemediationProfile.FACTUR_X),
    ],
)
def test_a_profile_is_read_back_from_its_value(value: str, profile: RemediationProfile) -> None:
    assert RemediationProfile(value) is profile

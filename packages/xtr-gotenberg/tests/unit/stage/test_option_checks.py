from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import RemediationProfile, StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage._option_checks import (
    check_http_url,
    check_opacity,
    check_pages,
    is_profile_pair,
)


@pytest.mark.parametrize("opacity", [None, 0, 0.5, 1])
def test_an_opacity_from_0_to_1_or_none_passes(opacity: float | None) -> None:
    check_opacity(StageOperation.STAMP_TEXT, opacity)


@pytest.mark.parametrize("opacity", [-0.1, 1.5])
def test_an_opacity_outside_0_to_1_is_refused_naming_the_stage(opacity: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"stamp-text stage.*opacity"):
        check_opacity(StageOperation.STAMP_TEXT, opacity)


@pytest.mark.parametrize(
    "url", [None, "http://tsa.example.com", "https://tsa.example.com:8443/rfc3161", "HTTPS://x"]
)
def test_an_absolute_http_or_https_url_or_none_passes(url: str | None) -> None:
    check_http_url(StageOperation.TIMESTAMP, "timestamp_url", url)


@pytest.mark.parametrize(
    "url", ["", "tsa.example.com", "/relative", "ftp://tsa.example.com", "http://", "http://[::1"]
)
def test_anything_but_an_absolute_http_url_is_refused_naming_the_option(url: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"timestamp stage.*timestamp_url"):
        check_http_url(StageOperation.TIMESTAMP, "timestamp_url", url)


def test_pages_holding_a_selection_pass() -> None:
    check_pages(StageOperation.SELECT, "1-3,5")


@pytest.mark.parametrize("pages", ["", "   "])
def test_blank_pages_are_missing(pages: str) -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"select stage.*pages"):
        check_pages(StageOperation.SELECT, pages)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (RemediationProfile.PDF_A_1A, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_A_3U, RemediationProfile.PDF_UA_1),
        (RemediationProfile.FACTUR_X, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_A_4F, RemediationProfile.PDF_UA_2),
        (RemediationProfile.PDF_UA_2, RemediationProfile.PDF_A_4),
    ],
)
def test_a_pdfa_profile_with_the_pdfua_profile_of_its_pdf_version_is_a_pair(
    first: RemediationProfile, second: RemediationProfile
) -> None:
    assert is_profile_pair(first, second)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_A_2B, RemediationProfile.PDF_UA_2),
        (RemediationProfile.PDF_A_2B, RemediationProfile.PDF_A_3B),
        (RemediationProfile.PDF_UA_1, RemediationProfile.PDF_UA_2),
        (RemediationProfile.PDF_UA_1, RemediationProfile.PDF_UA_1),
    ],
)
def test_any_other_two_profiles_are_no_pair(
    first: RemediationProfile, second: RemediationProfile
) -> None:
    assert not is_profile_pair(first, second)

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pytest
from xtr_dependency_injection import env

from xtr_gotenberg.bundle._option_checks import (
    COLOR,
    DURATION,
    HTTP_URL,
    LANGUAGE_TAG,
    check_above,
    check_at_least,
    check_between,
    check_finite,
    check_profiles,
    check_text,
    is_set,
    length_of,
    refused,
)
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from xtr_gotenberg.bundle._option_checks import TextForm


@dataclass(frozen=True, slots=True)
class _Options:
    number: float | None = None
    text: str | None = None
    length: str | float | None = None
    profile: tuple[RemediationProfile, ...] | None = None


def test_a_value_written_in_the_configuration_is_set() -> None:
    assert [is_set(value) for value in (0, "", False, 1.5)] == [True] * 4


def test_a_value_left_out_is_not_set() -> None:
    assert not is_set(None)


def test_a_value_read_from_the_environment_later_is_not_set() -> None:
    assert not is_set(env("GOTENBERG_SCALE", float))


def test_a_refusal_names_the_configuration_the_option_and_the_value() -> None:
    error = refused(_Options(number=5), "number", "must be small")

    assert str(error) == "The default number of _Options must be small; 5 given"


def test_at_least_takes_its_bound() -> None:
    check_at_least(_Options(number=1), "number", 1)


def test_at_least_refuses_below_its_bound() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="number of _Options must be 1 or"):
        check_at_least(_Options(number=0.5), "number", 1)


def test_above_refuses_its_bound() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="must be greater than 0"):
        check_above(_Options(number=0), "number", 0)


def test_above_takes_what_is_above_its_bound() -> None:
    check_above(_Options(number=0.01), "number", 0)


@pytest.mark.parametrize("number", [0.1, 2])
def test_between_takes_both_bounds(number: float) -> None:
    check_between(_Options(number=number), "number", (0.1, 2))


@pytest.mark.parametrize("number", [0.09, 2.01])
def test_between_refuses_what_is_outside_them(number: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"must be from 0\.1 to 2;"):
        check_between(_Options(number=number), "number", (0.1, 2))


@pytest.mark.parametrize("number", [float("nan"), float("inf")])
def test_finite_refuses_what_is_no_number(number: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="must be a finite number"):
        check_finite(_Options(number=number), "number")


def test_a_number_left_out_is_not_checked() -> None:
    check_at_least(_Options(), "number", 1)


def test_a_number_read_from_the_environment_later_is_not_checked() -> None:
    check_at_least(_Options(number=env("GOTENBERG_NUMBER", float)), "number", 1)


@pytest.mark.parametrize(
    ("form", "text"),
    [
        (DURATION, "1m30s"),
        (DURATION, ""),
        (COLOR, "#7ffe7f"),
        (LANGUAGE_TAG, "zh-Hans-CN"),
        (HTTP_URL, "https://tsa.example.com"),
    ],
)
def test_a_text_of_its_form_is_taken(form: TextForm, text: str) -> None:
    check_text(_Options(text=text), "text", form)


@pytest.mark.parametrize(
    ("form", "text", "description"),
    [
        (DURATION, "soon", "a duration"),
        (COLOR, "red", "a #rrggbb color"),
        (LANGUAGE_TAG, "en_US", "a language tag"),
        (HTTP_URL, "tsa.example.com", "an absolute http:// or https:// URL"),
    ],
)
def test_a_text_of_another_form_is_refused_saying_which_it_must_take(
    form: TextForm, text: str, description: str
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"must be {re.escape(description)}"):
        check_text(_Options(text=text), "text", form)


def test_a_text_read_from_the_environment_later_is_not_checked() -> None:
    check_text(_Options(text=env("GOTENBERG_COLOR")), "text", COLOR)


@pytest.mark.parametrize(("length", "number"), [("210mm", 210.0), (8.5, 8.5), ("-1in", -1.0)])
def test_a_length_is_read_as_its_number(length: str | float, number: float) -> None:
    assert length_of(_Options(length=length), "length") == number


def test_what_is_no_length_is_refused_naming_the_option() -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=r"length of _Options: '8\.5xx' is not"
    ):
        _ = length_of(_Options(length="8.5xx"), "length")


def test_a_length_left_out_has_no_number() -> None:
    assert length_of(_Options(), "length") is None


def test_a_length_read_from_the_environment_later_has_no_number_yet() -> None:
    assert length_of(_Options(length=env("GOTENBERG_WIDTH")), "length") is None


@pytest.mark.parametrize(
    "profiles",
    [
        None,
        (),
        (RemediationProfile.PDF_A_2B,),
        (RemediationProfile.PDF_A_3B, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_UA_2, RemediationProfile.PDF_A_4),
    ],
)
def test_one_profile_or_a_pair_a_pdf_can_conform_to_is_taken(
    profiles: tuple[RemediationProfile, ...] | None,
) -> None:
    check_profiles(_Options(profile=profiles), "profile")


@pytest.mark.parametrize(
    "profiles",
    [
        (RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_A_2B, RemediationProfile.PDF_A_3B),
        (RemediationProfile.PDF_A_3B, RemediationProfile.PDF_UA_1, RemediationProfile.PDF_UA_2),
    ],
)
def test_profiles_no_pdf_can_conform_to_together_are_refused(
    profiles: tuple[RemediationProfile, ...],
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="profile of _Options must be one"):
        check_profiles(_Options(profile=profiles), "profile")

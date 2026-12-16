"""The checks a default option goes through as its configuration is made.

Each is the check the builder's setter, or the stage its route runs, makes of the same option,
so a default every builder would refuse fails as the configuration is made — naming the
configuration and the option — rather than with every document made after it.

A value read from the environment — an ``env()`` placeholder — is not known yet, so it is not
checked here: the configuration is made again from the value once it is read, and checked then.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, TypeGuard, cast, final

from xtr_dependency_injection.config.env_placeholder import EnvPlaceholder

from xtr_gotenberg.enumeration import RemediationProfile, Unit
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage._option_checks import is_http_url, is_profile_pair

__all__ = [
    "COLOR",
    "DURATION",
    "HTTP_URL",
    "LANGUAGE_TAG",
    "TextForm",
    "check_above",
    "check_at_least",
    "check_between",
    "check_finite",
    "check_profiles",
    "check_text",
    "is_set",
    "length_of",
    "refused",
]


@final
@dataclass(frozen=True, slots=True)
class TextForm:
    """A form a text option must take: how to tell a text of it, and how to name it."""

    matches: Callable[[str], bool]
    description: str


# The forms the builders' setters check, each as its setter writes it.
_DURATION: Final = re.compile(r"0|(?:(?:\d+(?:\.\d*)?|\.\d+)(?:ns|us|µs|μs|ms|s|m|h))+")
_COLOR: Final = re.compile(r"#[0-9A-Fa-f]{6}")
_LANGUAGE_TAG: Final = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z]{4})?(?:-(?:[A-Za-z]{2}|[0-9]{3}))?")

DURATION: Final = TextForm(
    # An empty delay is no delay: the setter leaves it unset.
    lambda text: not text or _DURATION.fullmatch(text) is not None,
    "a duration such as '2s' or '500ms' (units h, m, s, ms, us, ns)",
)
COLOR: Final = TextForm(
    lambda text: _COLOR.fullmatch(text) is not None, "a #rrggbb color, such as '#7ffe7f'"
)
LANGUAGE_TAG: Final = TextForm(
    lambda text: _LANGUAGE_TAG.fullmatch(text) is not None,
    "a language tag, with a script and a region at most, such as 'en-AU'",
)
HTTP_URL: Final = TextForm(is_http_url, "an absolute http:// or https:// URL")


def is_set[T](value: T | None) -> TypeGuard[T]:
    """Tell whether ``value`` is written in the configuration: given, and not read later."""
    return value is not None and not isinstance(value, EnvPlaceholder)


def refused(config: object, option: str, requirement: str) -> InvalidBuilderConfigurationError:
    """Return the error refusing the value ``option`` of ``config`` holds.

    Args:
        config: The configuration holding the value.
        option: The field holding it, named after the builder's setter.
        requirement: What the value must be, as the rest of a sentence: ``must be ...``.
    """
    value = cast("object", getattr(config, option))
    return InvalidBuilderConfigurationError(
        f"The default {option} of {type(config).__name__} {requirement}; {value!r} given"
    )


def check_at_least(config: object, option: str, lowest: float) -> None:
    """Refuse a number below ``lowest``.

    Raises:
        InvalidBuilderConfigurationError: When the number ``option`` holds is below it.
    """
    number = _number(config, option)
    if number is not None and number < lowest:
        raise refused(config, option, f"must be {lowest:g} or more")


def check_above(config: object, option: str, lowest: float) -> None:
    """Refuse a number of ``lowest`` or below.

    Raises:
        InvalidBuilderConfigurationError: When the number ``option`` holds is not above it.
    """
    number = _number(config, option)
    if number is not None and number <= lowest:
        raise refused(config, option, f"must be greater than {lowest:g}")


def check_between(config: object, option: str, bounds: tuple[float, float]) -> None:
    """Refuse a number outside ``bounds``, both of which it may be.

    Raises:
        InvalidBuilderConfigurationError: When the number ``option`` holds is outside them.
    """
    lowest, highest = bounds
    number = _number(config, option)
    if number is not None and not lowest <= number <= highest:
        raise refused(config, option, f"must be from {lowest:g} to {highest:g}")


def check_finite(config: object, option: str) -> None:
    """Refuse an infinite number, or one that is no number at all.

    Raises:
        InvalidBuilderConfigurationError: When the number ``option`` holds is not finite.
    """
    number = _number(config, option)
    if number is not None and not math.isfinite(number):
        raise refused(config, option, "must be a finite number")


def check_text(config: object, option: str, form: TextForm) -> None:
    """Refuse a text not of ``form``.

    Raises:
        InvalidBuilderConfigurationError: When the text ``option`` holds is not of it.
    """
    text = _given(config, option)
    if isinstance(text, str) and not form.matches(text):
        raise refused(config, option, f"must be {form.description}")


def length_of(config: object, option: str) -> float | None:
    """Return the number of the length ``option`` holds, in the unit it is written in.

    Returns:
        The number, or ``None`` when no length is written in the configuration.

    Raises:
        InvalidBuilderConfigurationError: When ``option`` holds no length Gotenberg reads.
    """
    length = _given(config, option)
    if not isinstance(length, str | int | float):
        return None
    try:
        number, _ = Unit.parse(length)
    except InvalidBuilderConfigurationError as error:
        raise InvalidBuilderConfigurationError(
            f"The default {option} of {type(config).__name__}: {error}"
        ) from error
    return number


def check_profiles(config: object, option: str) -> None:
    """Refuse profiles no PDF conforms to at once: more than two, or two that are no pair.

    A pair joins a PDF/A profile, or Factur-X, with the PDF/UA profile of its PDF version.

    Raises:
        InvalidBuilderConfigurationError: When ``option`` holds such profiles.
    """
    match _given(config, option):
        case None | () | (RemediationProfile(),):
            return
        case (RemediationProfile() as first, RemediationProfile() as second) if is_profile_pair(
            first, second
        ):
            return
        case _:
            raise refused(
                config,
                option,
                "must be one profile, or a PDF/A profile, or Factur-X, with the PDF/UA profile "
                "of its PDF version",
            )


def _given(config: object, option: str) -> object:
    """Return what ``option`` holds when it is written in the configuration, else ``None``."""
    value = cast("object", getattr(config, option))
    return value if is_set(value) else None


def _number(config: object, option: str) -> float | None:
    """Return the number ``option`` holds when one is written in the configuration."""
    number = _given(config, option)
    return number if isinstance(number, int | float) else None

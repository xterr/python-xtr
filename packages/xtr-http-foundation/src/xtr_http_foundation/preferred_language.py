"""The languages a request asks for, and the locale an application answers it in."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from .accept_header import AcceptHeader

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["languages", "preferred_language"]

# A language tag, read in lower case with hyphens: a language — or one registered outside
# the standard list under an "i-" prefix — then optionally a script and a region. Whatever
# follows them, a variant, an extension or private use, is read past.
_LANGUAGE_TAG: Final = re.compile(
    r"([a-z]{2,3}|i-[a-z]{5,})(?:-([a-z]{4}))?(?:-([a-z]{2}))?(?:-.+)?"
)


def languages(request: ServerRequestInterface) -> list[str]:
    """Return the languages ``request`` asks for, the most wanted first.

    Each is read from the ``Accept-Language`` header into the form a locale is written in —
    ``en-us`` as ``en_US``, ``zh-hant-tw`` as ``zh_Hant_TW`` — keeping its language, script
    and region and leaving any variant, extension or private-use part out. Text that is no
    language tag comes back in lower case, any underscore read as a hyphen. A language is
    listed once: an entry repeated word for word counts by its last weight, and a language
    written two ways — ``en-US`` and ``en_us`` — is listed where it is wanted most. A
    language weighted ``0`` is listed too, after every language weighted more.

    Args:
        request: The request whose ``Accept-Language`` header is read. Every line of it the
            request carries is read, as one list.

    Returns:
        The languages, the most wanted first; empty when the request names none.
    """
    header = AcceptHeader.from_string(request.get_header_line("accept-language"))

    return list(dict.fromkeys(_locale(item.get_value()) for item in header.all().values()))


def preferred_language(
    request: ServerRequestInterface, locales: Sequence[str] | None = None
) -> str | None:
    """Return the locale to answer ``request`` in, out of the ``locales`` an application has.

    The languages the request asks for are tried in the order they are wanted, each as it
    was asked for first and then wider: ``fr_Latn_CH`` tries ``fr_Latn_CH``, ``fr_Latn``,
    ``fr_CH`` and ``fr``. A locale answers when it is the one tried or narrower than it —
    ``fr`` is answered by ``fr_FR`` — so a language wanted more wins over an exact match
    wanted less, and a language is never answered by another its code begins with: ``fi``
    is not ``fil``. A language weighted ``0`` is one the request refuses, and never answers.

    Args:
        request: The request whose ``Accept-Language`` header is read.
        locales: The locales the application can answer in, its own first choice first. Each
            is read the way the request's languages are, and comes back in that form:
            ``fr-ch`` as ``fr_CH``. ``None`` or empty to take the request's own first choice.

    Returns:
        The first locale that answers — or, when none does or the request names no language,
        the first locale. Without locales, the language the request wants most, or ``None``
        when it names none.
    """
    # A language weighted 0 is one the client refuses: listed, but never answered in.
    header = AcceptHeader.from_string(request.get_header_line("accept-language"))
    asked = list(
        dict.fromkeys(
            _locale(item.get_value()) for item in header.all().values() if item.get_quality() > 0
        )
    )
    if not locales:
        return asked[0] if asked else None

    available = [_locale(locale) for locale in locales]
    for language in asked:
        for tried in _widened(language):
            for locale in available:
                if locale == tried or locale.startswith(f"{tried}_"):
                    return locale

    return available[0]


def _components(locale: str) -> tuple[str, str | None, str | None]:
    """Return the language, script and region ``locale`` names, read without regard to case.

    Text that is no language tag is a language of its own: itself in lower case, any
    underscore read as a hyphen.
    """
    tag = locale.lower().replace("_", "-")
    matched = _LANGUAGE_TAG.fullmatch(tag)
    if matched is None:
        return tag, None, None

    language, script, region = matched.groups()

    return (
        language.removeprefix("i-"),
        script.capitalize() if script is not None else None,
        region.upper() if region is not None else None,
    )


def _joined(*components: str | None) -> str:
    """Return the components a locale is written with, joined by underscores."""
    return "_".join(component for component in components if component)


def _locale(text: str) -> str:
    """Return ``text`` written the way a locale is: ``en-us`` as ``en_US``."""
    return _joined(*_components(text))


def _widened(language: str) -> list[str]:
    """Return ``language`` and the wider languages it belongs to, the narrowest first.

    ``fr_Latn_CH`` gives ``fr_Latn_CH``, ``fr_Latn``, ``fr_CH`` and ``fr``: the script
    counts for more than the region.
    """
    name, script, region = _components(language)

    return list(
        dict.fromkeys(
            (_joined(name, script, region), _joined(name, script), _joined(name, region), name)
        )
    )

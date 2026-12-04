"""The locales a message is looked for in when the locale asked for has no translation of it."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from babel.core import get_global, parse_locale

from .assert_valid_locale import assert_valid_locale

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["LocaleFallbackProvider"]


def _parent_of(locale: str) -> str | None:
    """Return the locale ``locale`` falls back to first, or None when nothing is more general."""
    parent_exceptions: Mapping[str, str] = get_global("parent_exceptions")
    parent = parent_exceptions.get(locale)
    if parent is not None:
        return None if parent == "root" else parent
    if _has_unlikely_script(locale):
        return None
    # Cut at the last underscore, and at the last hyphen only when there is no underscore to
    # cut at: in `en_US.UTF-8` the hyphen belongs to the character set, not to a subtag.
    cut = locale.rfind("_")
    if cut <= 0:
        cut = locale.rfind("-")
    return locale[:cut] if cut > 0 else None


def _has_unlikely_script(locale: str) -> bool:
    """Return whether ``locale`` is a language and a script it is not usually written in.

    CLDR gives such a locale no parent, by a rule rather than by an entry in its table of
    parents, so the table alone would send ``sr_Latn`` on to ``sr``, Serbian in Cyrillic.
    """
    # Only `language_Script` qualifies; counting first spares a long locale being split into
    # its subtags at every step of its chain.
    if locale.count("_") != 1:
        return False
    try:
        language, _, script, *_ = parse_locale(locale)
    except ValueError:
        return False
    if script is None or f"{language}_{script}" != locale:
        return False
    likely_subtags: Mapping[str, str] = get_global("likely_subtags")
    likely_locale = likely_subtags.get(language)
    return likely_locale is not None and parse_locale(likely_locale)[2] != script


@final
class LocaleFallbackProvider:
    """Works out the locales to fall back through for a locale, the closest first.

    A locale falls back to the parent the Unicode CLDR names for it — ``en_AU`` to
    ``en_001``, English as used outside the United States; ``es_AR`` to ``es_419``, Latin
    American Spanish — or else to itself without its last subtag: ``en_US`` to ``en``,
    ``sl_Latn_IT`` to ``sl_Latn``. A language written in a script it is not usually written
    in has no parent, as CLDR has it: ``sr_Latn_RS`` falls back to ``sr_Latn`` and no
    further, ``sr`` being Serbian in Cyrillic. The configured fallback locales come last, in
    their order.

    CLDR names parents for locales spelled its way — subtags joined by underscores, a script
    capitalised — so ``en-AU`` and ``sr_latn`` are only cut short.
    """

    __slots__ = ("_fallback_locales",)

    def __init__(self, fallback_locales: Sequence[str] = ()) -> None:
        """Create a provider ending every chain with ``fallback_locales``.

        Args:
            fallback_locales: The locales to fall back to once a locale's own chain runs out,
                in order. A copy is kept.

        Raises:
            InvalidArgumentError: One of ``fallback_locales`` holds a character no locale is
                written with.
        """
        self._fallback_locales = tuple(fallback_locales)
        for fallback_locale in self._fallback_locales:
            assert_valid_locale(fallback_locale)

    def compute_fallback_locales(self, locale: str) -> list[str]:
        """Return the locales to look in, in order, for a message ``locale`` lacks.

        Args:
            locale: The locale asked for. It is never part of the answer, even when it is one
                of the configured fallback locales.

        Returns:
            The locale's chain of ever more general locales, then the configured fallback
            locales; each locale once, where it first comes.

        Raises:
            InvalidArgumentError: ``locale`` holds a character no locale is written with.
        """
        assert_valid_locale(locale)
        fallback_locales: dict[str, None] = {}
        parent = _parent_of(locale)
        while parent is not None:
            fallback_locales[parent] = None
            parent = _parent_of(parent)
        for fallback_locale in self._fallback_locales:
            if fallback_locale != locale:
                fallback_locales[fallback_locale] = None
        return list(fallback_locales)

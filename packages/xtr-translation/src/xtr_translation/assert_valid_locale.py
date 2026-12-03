"""Refuse a locale holding a character no locale identifier is written with."""

from __future__ import annotations

import re

from xtr_translation_contracts import InvalidArgumentError

__all__ = ["assert_valid_locale"]

# ASCII letters and digits, `_` and `-` between subtags, `.` before a character set
# (`fr_FR.UTF8`) and `@` before a modifier (`sr@latin`). Both cases are spelled out rather
# than matched case-insensitively, which would also let in letters outside ASCII that fold to
# one inside it, such as the Kelvin sign.
_LOCALE = re.compile(r"[A-Za-z0-9@_.\-]*")


def assert_valid_locale(locale: str) -> None:
    """Refuse ``locale`` unless it is written only with the characters locales are written with.

    A locale ends up in the names of catalogue files and in cache keys, so a space, a slash, a
    line break or a letter outside ASCII is stopped here, before it reaches either. Only the
    characters are checked: a locale nothing is translated into passes, and so does the empty
    string.

    Args:
        locale: The locale to check.

    Raises:
        InvalidArgumentError: ``locale`` holds a character other than an ASCII letter or digit,
            ``_``, ``-``, ``.`` or ``@``.
    """
    if _LOCALE.fullmatch(locale) is None:
        raise InvalidArgumentError(
            f"Invalid locale {locale!r}: a locale is written with ASCII letters, digits, "
            "'_', '-', '.' and '@' only."
        )

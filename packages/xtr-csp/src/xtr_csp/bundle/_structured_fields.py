"""The keys and strings the structured headers the bundle writes can carry.

``Reporting-Endpoints`` and ``Permissions-Policy`` are dictionaries of
structured fields, and the cross-origin policies name their reporting group in
a parameter. A browser drops the whole header over one key or string its
grammar refuses, and a line break in one would end the header itself — the
server then fails every response — so each is checked when the configuration
is built.
"""

from __future__ import annotations

import re
from typing import Final

from xtr_csp.exception import InvalidConfigurationError

__all__ = ["check_key", "check_string"]

# A lowercase letter or "*", then lowercase letters, digits, "_", "-", "." and "*".
_KEY: Final = re.compile(r"[a-z*][a-z0-9_\-.*]*")

# Written between double quotes: visible ASCII, but neither the quote nor the backslash that
# would escape it. A string's space is left out too: no URL or origin holds one.
_STRING: Final = re.compile(r"[!#-\[\]-~]+")


def check_key(setting: str, key: str) -> None:
    """Refuse ``key``, a name of ``setting``, unless the header can carry it as a key.

    Raises:
        InvalidConfigurationError: Naming ``setting`` and ``key``.
    """
    if _KEY.fullmatch(key) is None:
        raise InvalidConfigurationError(
            setting,
            f"{key!r} is not a name the header can carry: one starts with a lowercase letter"
            " or '*', and holds only lowercase letters, digits, '_', '-', '.' and '*'",
        )


def check_string(setting: str, value: str) -> None:
    """Refuse ``value``, of ``setting``, unless the header can carry it between quotes.

    Raises:
        InvalidConfigurationError: Naming ``setting`` and ``value``.
    """
    if _STRING.fullmatch(value) is None:
        raise InvalidConfigurationError(
            setting,
            f"{value!r} is not a value the header can carry: one is visible ASCII characters,"
            " with no whitespace, '\"' or '\\'",
        )

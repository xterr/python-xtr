"""The name a user gives a passkey, kept as it reads."""

from __future__ import annotations

import unicodedata
from typing import Final

from xtr_security_webauthn.exception.invalid_data_error import InvalidDataError

__all__ = ["MAX_LABEL_LENGTH", "normalized_label"]

MAX_LABEL_LENGTH: Final = 64
"""The most characters a label may have, once composed and trimmed."""

_REFUSED_CATEGORIES: Final = frozenset({"Cc", "Cf", "Cs"})
"""Control characters, and the format characters — bidirectional overrides, zero-width
characters, byte order marks — that make a label read otherwise than it is; and lone
surrogates, which JSON's escapes can carry but no UTF-8 store or answer can write."""


def normalized_label(text: str) -> str:
    """Return ``text`` composed (NFC) and trimmed, as a passkey's label is stored.

    The label is shown back in the list of a user's passkeys, beside the
    device it names; a format character in it could reorder what the list
    shows or hide part of it, so a label holding a control or a format
    character anywhere is refused rather than cleaned. Composing first makes
    one label stored one way, however the browser decomposed it. A lone
    surrogate is refused too: JSON's escapes can carry one, and the store
    would fail to write it as UTF-8.

    Raises:
        InvalidDataError: When nothing is left once trimmed, more than 64
            characters are, or a control character, a format character or a
            lone surrogate is among them.
    """
    label = unicodedata.normalize("NFC", text).strip()
    if not 1 <= len(label) <= MAX_LABEL_LENGTH:
        raise InvalidDataError(
            f"A passkey's label has 1 to {MAX_LABEL_LENGTH} characters; this one has {len(label)}."
        )
    if any(unicodedata.category(character) in _REFUSED_CATEGORIES for character in label):
        raise InvalidDataError(
            "A passkey's label holds no control character, format character or lone surrogate."
        )
    return label

"""Reading base64url text as the bytes it stands for, any other alphabet refused first.

The step writes two things as base64url (RFC 4648, section 5): the encryption
keys an application mints, and the halves of a trusted browser's cookie. A
lenient decoder drops — or, in a later Python, warns of and then drops —
characters outside the alphabet it decodes, so text no encoder here wrote, a
``+`` or a ``/`` of plain base64 among them, could read as other bytes than it
shows. So the text is matched against the alphabet in full before it is
decoded, and anything else is no base64url at all.
"""

from __future__ import annotations

import base64
import binascii
import re
from typing import Final

__all__ = ["BASE64URL", "decoded_base64url"]

BASE64URL: Final = re.compile(r"[A-Za-z0-9_-]+={0,2}")
"""Base64url as RFC 4648 section 5 writes it, padding optional: matched in full."""


def decoded_base64url(text: str) -> bytes | None:
    """Return the bytes ``text`` is the base64url of, padded or not; ``None`` when it is none.

    Text holding any character outside the alphabet, padding anywhere but at
    its end, or a length no encoding has, is none.
    """
    if BASE64URL.fullmatch(text) is None:
        return None
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except binascii.Error, ValueError:
        return None

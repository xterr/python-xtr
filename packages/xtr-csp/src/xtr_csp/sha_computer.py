"""Hashes inline code, so a policy can allow exactly that code and nothing else."""

from __future__ import annotations

import base64
import hashlib
import re
from typing import Literal, final

from .exception import InvalidInlineContentError

__all__ = ["ShaComputer"]


@final
class ShaComputer:
    """Computes the hash a policy names to allow one inline script or style.

    A hash, unlike a nonce, stays the same on every response, so a page
    whose inline code never changes can be allowed without minting anything
    per request.
    """

    __slots__ = ("_algorithm",)

    def __init__(self, algorithm: Literal["sha256", "sha384", "sha512"]) -> None:
        """Hash with ``algorithm``, one of the three a browser accepts in a policy."""
        self._algorithm = algorithm

    def compute(self, content: str) -> str:
        """Return ``content``'s hash as a policy writes it, unquoted: ``<algorithm>-<base64>``."""
        digest = hashlib.new(self._algorithm, content.encode()).digest()
        return f"{self._algorithm}-{base64.b64encode(digest).decode()}"

    def compute_for_tag(self, html: str, tag: Literal["script", "style"]) -> str:
        """Return the hash of the inner text of the one ``tag`` element ``html`` holds.

        The browser hashes the element's text exactly as written, whitespace
        included, so that is what is hashed — never the tags around it.

        Raises:
            InvalidInlineContentError: ``html`` holds no ``tag`` element, more
                than one, or anything but whitespace around it.
        """
        opening = rf"<{tag}\b[^>]*>"
        found = len(re.findall(opening, html, re.IGNORECASE))
        if found != 1:
            raise InvalidInlineContentError(
                tag, f"it must hold exactly one <{tag}> element, not {found}"
            )
        element = re.fullmatch(rf"\s*{opening}(.*)</{tag}>\s*", html, re.IGNORECASE | re.DOTALL)
        if element is None:
            raise InvalidInlineContentError(
                tag, f"it must hold the <{tag}> element and nothing else"
            )
        return self.compute(element.group(1))

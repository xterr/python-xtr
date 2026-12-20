"""Inline content to hash is not one element of the expected kind."""

from __future__ import annotations

from .csp_error import CspError

__all__ = ["InvalidInlineContentError"]


class InvalidInlineContentError(CspError, ValueError):
    """Inline content to hash is not one element of the expected kind.

    A hash allows exactly the text of one ``<script>`` or ``<style>`` element.
    Hashing anything else — no element, two of them, markup around one —
    yields a signature that matches nothing the browser runs, and the inline
    code would be blocked with no hint why.

    Attributes:
        tag: The element expected, ``script`` or ``style``.
        reason: What is wrong with the content.
    """

    tag: str
    reason: str

    def __init__(self, tag: str, reason: str) -> None:
        """Record the element expected and what is wrong with the content."""
        self.tag = tag
        self.reason = reason
        super().__init__(f"invalid inline <{tag}> content: {reason}")

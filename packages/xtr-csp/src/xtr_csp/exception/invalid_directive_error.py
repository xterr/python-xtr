"""A policy names a directive that does not exist, or gives one a value it cannot take."""

from __future__ import annotations

from .csp_error import CspError

__all__ = ["InvalidDirectiveError"]


class InvalidDirectiveError(CspError, ValueError):
    """A policy names a directive that does not exist, or gives one a value it cannot take.

    Raised when the policy is built, not when its header is written: a browser
    ignores a directive it does not know, so a misspelt one would otherwise
    leave the page unprotected without a word.

    Attributes:
        directive: The directive's name, as the policy wrote it.
        reason: What is wrong with it.
    """

    directive: str
    reason: str

    def __init__(self, directive: str, reason: str) -> None:
        """Record the directive and what is wrong with it."""
        self.directive = directive
        self.reason = reason
        super().__init__(f'invalid directive "{directive}": {reason}')

"""Inline code asked to be allowed after the response's policy was sent."""

from __future__ import annotations

from .csp_error import CspError

__all__ = ["PolicySealedError"]


class PolicySealedError(CspError, RuntimeError):
    """Inline code asked to be allowed after the response's policy was sent.

    A hash names one exact piece of inline code, so it can only join the policy
    once that code is known. A streamed response sends its headers before its
    body renders: a hash asked for while the body renders would never reach the
    browser, and the code would be blocked with no hint why. A nonce has no such
    limit, since it is minted before the headers leave.

    Attributes:
        directive: The directive the hash was meant for.
    """

    directive: str

    def __init__(self, directive: str) -> None:
        """Record the directive the hash was meant for."""
        self.directive = directive
        super().__init__(
            f"cannot add a hash to {directive}: the policy was already sent, and inline hashes "
            "cannot be used in a streamed response; use the nonce instead"
        )

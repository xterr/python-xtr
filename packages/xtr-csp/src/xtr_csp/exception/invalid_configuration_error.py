"""A security header setting holds a value the header cannot carry."""

from __future__ import annotations

from .csp_error import CspError

__all__ = ["InvalidConfigurationError"]


class InvalidConfigurationError(CspError, ValueError):
    """A security header setting holds a value the header cannot carry.

    A browser ignores a header value it cannot read, so a misspelt referrer
    policy or framing option would leave every page unprotected without a word.
    Settings are therefore checked when the configuration is built.

    Attributes:
        setting: The setting at fault, as the configuration names it.
        reason: What is wrong with its value.
    """

    setting: str
    reason: str

    def __init__(self, setting: str, reason: str) -> None:
        """Record the setting at fault and what is wrong with its value."""
        self.setting = setting
        self.reason = reason
        super().__init__(f'invalid "{setting}" setting: {reason}')

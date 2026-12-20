"""An asset package is configured in a way it cannot be served."""

from __future__ import annotations

from .asset_error import AssetError

__all__ = ["InvalidConfigurationError"]


class InvalidConfigurationError(AssetError, ValueError):
    """An asset package is configured in a way it cannot be served.

    Raised when the configuration is built — or, for what depends on the
    other bundles an application lists, when the container is — rather than
    at the first URL a template asks for, so a mistake stops the application
    at startup instead of breaking a page.

    Also a :class:`ValueError`, as a configuration value at fault is.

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

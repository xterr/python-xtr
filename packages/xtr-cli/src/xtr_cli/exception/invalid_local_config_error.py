"""A local server configuration that cannot be used as written."""

from __future__ import annotations

from typing import final

from .cli_error import CliError

__all__ = ["InvalidLocalConfigError"]


@final
class InvalidLocalConfigError(CliError):
    """The ``.xtr.local.toml`` cannot be read, or holds something it may not.

    Attributes:
        file: The configuration file the problem is in.
        reason: What is wrong with it, naming the key where there is one.
    """

    file: str
    reason: str

    def __init__(self, file: str, reason: str) -> None:
        """Record the file and what is wrong with it."""
        self.file = file
        self.reason = reason
        super().__init__(f"{file}: {reason}")

"""A context that is told where the application is served from."""

from __future__ import annotations

from typing import final, override

from .context_interface import ContextInterface

__all__ = ["NullContext"]


@final
class NullContext(ContextInterface):
    """A context that is told where the application is served from, once.

    For URLs built with no request to read it from — a console command, a
    worker, an email rendered in the background — where the application's
    public address is configuration rather than something a connection says.
    """

    __slots__ = ("_base_path", "_secure")

    def __init__(self, base_path: str, secure: bool) -> None:
        """Answer every question with what is given here.

        Args:
            base_path: The path the application is served under, ``""`` at
                the root.
            secure: Whether its pages are served over HTTPS.
        """
        self._base_path = base_path
        self._secure = secure

    @override
    async def base_path(self) -> str:
        """Return the base path it was given."""
        return self._base_path

    @override
    async def is_secure(self) -> bool:
        """Return whether it was told the application is served securely."""
        return self._secure

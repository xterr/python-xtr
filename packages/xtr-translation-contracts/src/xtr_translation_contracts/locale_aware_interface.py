"""What a service that follows the current locale answers to."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["LocaleAwareInterface"]


@runtime_checkable
class LocaleAwareInterface(Protocol):
    """Gets and sets the current locale.

    The seam locale propagation runs through: whatever decides the locale — a request, a
    command option, a unit of work — tells every locale-aware service once, and each service
    answers from then on in that locale without being passed it call by call.
    """

    def set_locale(self, locale: str) -> None:
        """Make ``locale`` the current locale.

        Args:
            locale: The locale every later answer is to use.

        Raises:
            InvalidArgumentError: If the locale contains invalid characters.
        """
        ...

    def get_locale(self) -> str:
        """Return the current locale."""
        ...

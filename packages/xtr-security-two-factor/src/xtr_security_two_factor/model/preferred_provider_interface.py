"""A user who names the second factor they would rather be asked for first."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["PreferredProviderInterface"]


@runtime_checkable
class PreferredProviderInterface(Protocol):
    """Implemented by an application's user class to say which factor to ask for first.

    A user with several second factors is asked for one at a time. One who
    keeps an authenticator app at hand but rarely reads their email would
    rather not be offered the email code first; the default decider reads
    the preference off the user when a second step starts.
    """

    def get_preferred_two_factor_provider(self) -> str | None:
        """Return the name of the provider to ask for first, or ``None`` for no preference."""
        ...

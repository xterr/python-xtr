"""What tells the identifier a user provider loads a user by from the one typed."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["UserIdentifierNormalizerInterface"]


@runtime_checkable
class UserIdentifierNormalizerInterface(Protocol):
    """Turns the username typed into the identifier the firewall's user provider loads by.

    A username-first sign-in looks a user's passkeys up by that identifier,
    before any user is loaded — the user provider is never asked, so the
    answer cannot tell who exists. A provider folding case, or trimming,
    loads ``Ada@Example.com`` and ``ada@example.com`` as one user; the
    lookup must fold them alike, and the provider does not say how it does, so
    the application names its rule here. Without one, the identifier is taken
    as typed — which is what every provider the security family ships matches.
    """

    def normalize(self, identifier: str) -> str:
        """Return the identifier the user provider would load ``identifier`` as."""
        ...

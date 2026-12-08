"""A fresh sign-in the client demanded, as the request returning from it carries it."""

from __future__ import annotations

from typing import final

__all__ = ["ReAuthenticationDemand"]


@final
class ReAuthenticationDemand:
    """When a fresh sign-in the client demanded was asked for, on the request returning from it.

    A client demands a fresh sign-in with ``prompt=login``, ``max_age=0``, or
    a ``max_age`` the end-user's sign-in is older than. The prompt step sends
    them to sign in again, and their session keeps the request to return to
    and when the demand was made. On the way back — the request kept, and a
    consent form posting it back — the prompt step records that moment here,
    and the ID token states only what was proven since: a method proven at an
    earlier sign-in, and carried over to the token by the next one, is no
    part of the sign-in the client demanded.

    One per request, the container's to build: empty until the prompt step
    records a demand, so any other request states whatever its token proves.
    """

    __slots__ = ("_asked_at",)

    def __init__(self) -> None:
        """Start carrying no demand."""
        self._asked_at: int | None = None

    def get_asked_at(self) -> int | None:
        """Return when the sign-in this request returns from was demanded, or ``None``.

        In seconds since the epoch, as the token's proofs are.
        """
        return self._asked_at

    def set_asked_at(self, asked_at: int) -> None:
        """Record that this request returns from a sign-in demanded at ``asked_at``."""
        self._asked_at = asked_at

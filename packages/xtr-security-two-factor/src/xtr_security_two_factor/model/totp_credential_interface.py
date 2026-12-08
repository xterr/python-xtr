"""What a stored authenticator-app enrolment answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["TotpCredentialInterface"]


@runtime_checkable
class TotpCredentialInterface(Protocol):
    """A user's authenticator app, as the second step keeps it.

    One per user and realm: the secret the app was given — encrypted, never in
    the clear —, the shape of the codes it shows, when the user proved the app
    works, and the time step the last accepted code belonged to, so that no
    code is accepted twice.

    Every value is a plain one — text, a whole number, an instant — so a store
    of any kind keeps it as it stands.
    """

    def get_identifier(self) -> str:
        """Return the identifier this enrolment is stored under."""
        ...

    def get_realm(self) -> str:
        """Return the realm the enrolment belongs to."""
        ...

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who enrolled the app."""
        ...

    def get_secret(self) -> str:
        """Return the app's secret as it is stored: encrypted, never in the clear."""
        ...

    def get_algorithm(self) -> str:
        """Return the hash the codes are computed with: ``sha1``, ``sha256`` or ``sha512``."""
        ...

    def get_digits(self) -> int:
        """Return how many digits a code has."""
        ...

    def get_period(self) -> int:
        """Return how many seconds a code lasts: the length of one time step."""
        ...

    def get_created_at(self) -> datetime:
        """Return when the enrolment began."""
        ...

    def get_confirmed_at(self) -> datetime | None:
        """Return when the user proved the app with a code, or ``None`` until then."""
        ...

    def is_confirmed(self) -> bool:
        """Tell whether the user proved the app works, which a sign-in needs."""
        ...

    def confirm(self, confirmed_at: datetime) -> Self:
        """Record that the user proved the app at ``confirmed_at``, and answer the enrolment."""
        ...

    def get_last_used_time_step(self) -> int | None:
        """Return the time step the last accepted code belonged to, or ``None``."""
        ...

    def get_last_used_at(self) -> datetime | None:
        """Return when a code was last accepted, or ``None``."""
        ...

    def is_time_step_used(self, time_step: int) -> bool:
        """Tell whether a code of ``time_step`` can no longer be accepted.

        It cannot once a code of that step, or of a later one, was: a code is
        good once, and an older one has been overtaken.
        """
        ...

    def use_time_step(self, time_step: int, used_at: datetime) -> Self:
        """Record that a code of ``time_step`` was accepted at ``used_at``; answer the enrolment."""
        ...

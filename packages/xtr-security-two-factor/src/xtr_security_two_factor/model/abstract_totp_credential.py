"""The stored authenticator-app enrolment every class of one starts from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, override

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["AbstractTotpCredential"]


# Deliberately not a subclass of TotpCredentialInterface, although it
# satisfies it: an application maps its own class on this base together with a
# declarative base of its own, and a contract built by the typing machinery
# cannot share a class with a mapped base built by a different one — the two
# metaclasses collide and the application's class cannot be defined at all.
# Every reader here takes the contract, so nothing is lost by not declaring it.
class AbstractTotpCredential:
    """Holds a user's authenticator-app enrolment, and nothing about how it is stored.

    The base an application extends when its enrolments need columns of their
    own; :class:`~xtr_security_two_factor.model.totp_credential.TotpCredential`
    is the one shipped, and a deployment that needs no more uses it.

    An enrolment starts unconfirmed: the app was handed a secret, and nothing
    yet says it holds it. A sign-in waits for the user to prove it with a
    code, which :meth:`confirm` records. Until then a user keeps the app
    confirmed before, if any: an enrolment is stored as confirmed or as
    begun, one of each per user and realm. The codes default to the shape every
    authenticator app reads — six digits, a new one every thirty seconds, SHA-1
    — and the secret is held as the encrypter wrote it, never in the clear.

    Not slotted: a mapped class keeps its state where the mapping looks for it.
    """

    def __init__(  # noqa: PLR0913 -- one parameter per value an enrolment starts with
        self,
        identifier: str,
        realm: str,
        user_identifier: str,
        *,
        secret: str,
        created_at: datetime,
        algorithm: str = "sha1",
        digits: int = 6,
        period: int = 30,
    ) -> None:
        """Start the enrolment ``identifier`` of ``user_identifier`` in ``realm``, unconfirmed.

        Args:
            identifier: What the enrolment is stored under.
            realm: The realm the user's second factors are kept under.
            user_identifier: The user who enrolled the app.
            secret: The app's secret, encrypted.
            created_at: When the enrolment began.
            algorithm: The hash the codes are computed with.
            digits: How many digits a code has.
            period: How many seconds a code lasts.
        """
        self._identifier: str = identifier
        self._realm: str = realm
        self._user_identifier: str = user_identifier
        self._secret: str = secret
        self._algorithm: str = algorithm
        self._digits: int = digits
        self._period: int = period
        self._created_at: datetime = created_at
        self._confirmed: bool = False
        self._confirmed_at: datetime | None = None
        self._last_used_time_step: int | None = None
        self._last_used_at: datetime | None = None

    def get_identifier(self) -> str:
        """Return the identifier this enrolment is stored under."""
        return self._identifier

    def get_realm(self) -> str:
        """Return the realm the enrolment belongs to."""
        return self._realm

    def get_user_identifier(self) -> str:
        """Return the identifier of the user who enrolled the app."""
        return self._user_identifier

    def get_secret(self) -> str:
        """Return the app's secret as it is stored: encrypted, never in the clear."""
        return self._secret

    def get_algorithm(self) -> str:
        """Return the hash the codes are computed with."""
        return self._algorithm

    def get_digits(self) -> int:
        """Return how many digits a code has."""
        return self._digits

    def get_period(self) -> int:
        """Return how many seconds a code lasts: the length of one time step."""
        return self._period

    def get_created_at(self) -> datetime:
        """Return when the enrolment began."""
        return self._created_at

    def get_confirmed_at(self) -> datetime | None:
        """Return when the user proved the app with a code, or ``None`` until then."""
        return self._confirmed_at

    def is_confirmed(self) -> bool:
        """Tell whether the user proved the app works, which a sign-in needs."""
        return self._confirmed

    def confirm(self, confirmed_at: datetime) -> Self:
        """Record that the user proved the app at ``confirmed_at``, and answer the enrolment."""
        self._confirmed = True
        self._confirmed_at = confirmed_at

        return self

    def get_last_used_time_step(self) -> int | None:
        """Return the time step the last accepted code belonged to, or ``None``."""
        return self._last_used_time_step

    def get_last_used_at(self) -> datetime | None:
        """Return when a code was last accepted, or ``None``."""
        return self._last_used_at

    def is_time_step_used(self, time_step: int) -> bool:
        """Tell whether a code of ``time_step`` can no longer be accepted.

        It cannot once a code of that step, or of a later one, was: a code is
        good once, and an older one has been overtaken.
        """
        last = self._last_used_time_step

        return last is not None and time_step <= last

    def use_time_step(self, time_step: int, used_at: datetime) -> Self:
        """Record that a code of ``time_step`` was accepted at ``used_at``; answer the enrolment."""
        self._last_used_time_step = time_step
        self._last_used_at = used_at

        return self

    @override
    def __repr__(self) -> str:
        """Name the type, the realm and whether the app was proven: never the secret or the user."""
        return f"{type(self).__name__}(realm={self._realm!r}, confirmed={self.is_confirmed()})"

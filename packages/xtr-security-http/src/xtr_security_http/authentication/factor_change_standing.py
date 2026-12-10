"""Where a finished sign-in stands, as a guard weighs whether it may change a user's factors."""

from __future__ import annotations

from enum import StrEnum

__all__ = ["FactorChangeStanding"]


class FactorChangeStanding(StrEnum):
    """Whether a finished sign-in may change what protects the account now, and if not, why.

    A string enum: each value is the error code a route refusing the change
    answers with, so every package managing factors — the second step's
    enrolment, passkeys — refuses with the same words.
    """

    RECENT = "recent"
    """A sign-in that may change the factors now."""

    REAUTHENTICATION_REQUIRED = "reauthentication_required"
    """A sign-in too old to change the factors: the user signs in again first."""

    SECOND_FACTOR_REQUIRED = "second_factor_required"
    """A sign-in that proved no second factor while the user holds one in the realm.

    Signing in again would not help where the step was skipped — an allowed
    address, a condition — so the change is refused outright.
    """

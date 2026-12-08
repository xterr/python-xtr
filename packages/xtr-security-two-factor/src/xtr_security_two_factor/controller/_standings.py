"""Where a finished sign-in stands, as the enrolment routes weigh whether it may change factors."""

from __future__ import annotations

from typing import Final

__all__ = ["REAUTHENTICATION_REQUIRED", "RECENT", "SECOND_FACTOR_REQUIRED"]

RECENT: Final = "recent"
"""A sign-in that may change the factors now."""

SECOND_FACTOR_REQUIRED: Final = "second_factor_required"
"""A sign-in that proved no second factor while the user holds one."""

REAUTHENTICATION_REQUIRED: Final = "reauthentication_required"
"""A sign-in too old — or one a trusted browser let past the step — to change the factors."""

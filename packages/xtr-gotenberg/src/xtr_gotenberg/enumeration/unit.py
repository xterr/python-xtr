"""The units a length Gotenberg reads is written in."""

from __future__ import annotations

import math
from enum import StrEnum, unique

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

__all__ = ["Unit"]


@unique
class Unit(StrEnum):
    """A unit a length Gotenberg reads is written in.

    Gotenberg takes a paper side or a margin as a number followed by one of these suffixes, and
    reads a bare number as inches.
    """

    POINTS = "pt"
    PIXELS = "px"
    INCHES = "in"
    MILLIMETERS = "mm"
    CENTIMETERS = "cm"
    PICAS = "pc"

    @classmethod
    def parse(cls, length: str | float) -> tuple[float, Unit]:
        """Split a length into its number and its unit, as Gotenberg reads it.

        Args:
            length: A number, optionally followed by a unit's suffix — ``"8.5in"``,
                ``"210mm"``. A bare number, or a number given as one, is in inches.

        Returns:
            The number and the unit it is in.

        Raises:
            InvalidBuilderConfigurationError: When ``length`` is not a finite number followed by
                nothing or by one of the suffixes: Gotenberg would answer it with a 400.
        """
        text = str(length)
        unit = next((suffix for suffix in cls if text.endswith(suffix)), cls.INCHES)
        try:
            number = float(text.removesuffix(unit))
        except ValueError:
            raise _not_a_length(length) from None
        if not math.isfinite(number):
            raise _not_a_length(length)
        return number, unit


def _not_a_length(length: str | float) -> InvalidBuilderConfigurationError:
    *others, last = Unit
    return InvalidBuilderConfigurationError(
        f"'{length}' is not a length: want a number, optionally followed by "
        f"{', '.join(others)} or {last}"
    )

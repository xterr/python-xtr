"""A Gotenberg release number, read from text and compared by precedence."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering
from typing import Final, final, override

from xtr_gotenberg.exception import VersionCompatibilityError

__all__ = ["Version"]

_VERSION: Final = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?")


@final
@total_ordering
@dataclass(frozen=True, slots=True)
class Version:
    """A Gotenberg release number: ``9.14.0``, or a pre-release such as ``9.14.0-rc1``.

    Versions compare by release, each part as a number, so ``9.10.0`` follows ``9.2.0``; a
    pre-release comes before the release it leads to, as the floor checks need: a server
    running ``9.14.0-rc1`` has not reached ``9.14.0``.
    """

    major: int
    minor: int
    patch: int
    suffix: str | None = None
    """What follows the ``-`` of a pre-release, or ``None`` for a release."""

    @classmethod
    def parse(cls, text: str) -> Version:
        """Read a version as Gotenberg writes it: on ``/version``, in ``Gotenberg-Version``.

        Args:
            text: ``X.Y.Z``, optionally followed by ``-`` and a suffix, with nothing around it.

        Returns:
            The version it names.

        Raises:
            VersionCompatibilityError: When ``text`` is not a version: a server, or a
                configuration, giving one cannot be checked against what this library needs.
        """
        matched = _VERSION.fullmatch(text)
        if matched is None:
            raise VersionCompatibilityError(
                f"'{text}' is not a Gotenberg version: want X.Y.Z, optionally followed by "
                "-suffix, such as 9.14.0"
            )
        major, minor, patch, suffix = matched.group(1, 2, 3, 4)
        return cls(int(major), int(minor), int(patch), suffix)

    def __lt__(self, other: Version) -> bool:
        """Tell whether this version precedes ``other``."""
        return self._precedence() < other._precedence()

    @override
    def __str__(self) -> str:
        release = f"{self.major}.{self.minor}.{self.patch}"
        return release if self.suffix is None else f"{release}-{self.suffix}"

    def _precedence(self) -> tuple[int, int, int, bool, str]:
        # A release sorts after its pre-releases: False < True.
        return (self.major, self.minor, self.patch, self.suffix is None, self.suffix or "")

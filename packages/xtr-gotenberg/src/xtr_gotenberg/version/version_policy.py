"""Which Gotenberg releases this library talks to.

The routes and form fields it sends are those of Gotenberg 9, checked against
:data:`PINNED`. A server older than :data:`MINIMUM` does not have them at all and is
refused before anything is sent. One older than :data:`PINNED` has most of them, so the
request goes ahead and the gap is logged as a warning: an option introduced after that
server's release is answered with a 400 naming it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_gotenberg.exception import VersionCompatibilityError
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

__all__ = ["MINIMUM", "PINNED", "check"]

MINIMUM: Final = Version.parse("9.0.0")
"""The oldest release this library talks to."""

PINNED: Final = Version.parse("9.14.0")
"""The release whose routes and form fields this library sends."""


def check(version: Version, logger: LoggerInterface | None) -> None:
    """Refuse a server older than :data:`MINIMUM`, and warn about one older than :data:`PINNED`.

    Args:
        version: The release the Gotenberg server runs.
        logger: Where a server older than :data:`PINNED` is reported. ``None`` reports
            nothing.

    Raises:
        VersionCompatibilityError: When ``version`` is older than :data:`MINIMUM`.
    """
    if version < MINIMUM:
        raise VersionCompatibilityError(
            f"Gotenberg {version} is older than {MINIMUM}, the oldest release this library "
            f"talks to; upgrade the server to Gotenberg {PINNED}."
        )

    if version < PINNED and logger is not None:
        logger.warning(
            "Gotenberg {version} is older than {pinned}, the release this library is built "
            "against; an option the server does not know yet is answered with a 400.",
            {"version": str(version), "pinned": str(PINNED)},
        )

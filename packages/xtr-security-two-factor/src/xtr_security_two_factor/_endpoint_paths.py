"""Where each route of the step lives by default, and what it is called.

Two things read these: the route loaders, which contribute each route at its
default path under its name, and an application building a URL to one by name.
A page finds a route by the endpoint it calls instead — an identity no move or
rename in a routes file changes — so what it links to is always what is served.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["EMAIL_RESEND_PATH", "ROUTE_NAMES"]

#: Where a pending sign-in asks for its emailed code again.
EMAIL_RESEND_PATH: Final = "/2fa/email/resend"

#: What each route is called, so an application can build a URL to one.
#: Read-only: two modules read it and neither owns it, so neither may change
#: what the other sees.
ROUTE_NAMES: Final[Mapping[str, str]] = MappingProxyType(
    {
        EMAIL_RESEND_PATH: "two_factor_email_resend",
    },
)

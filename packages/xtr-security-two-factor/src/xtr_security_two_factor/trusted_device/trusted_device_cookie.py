"""The trusted-browser cookie a step staged, before any response existed."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_http_foundation import cleared_cookie_header_value, cookie_header_value

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["TrustedDeviceCookie"]


@final
@dataclass(frozen=True, slots=True)
class TrustedDeviceCookie:
    """One trusted-browser cookie: its shape, and the value it is set to or cleared of.

    The second step trusts, honours or forgets a browser while a login is
    still being decided — long before a response exists — so it stages the
    whole cookie on the request, and the response pass writes it onto
    whatever response is finally sent. The same class carries the cookie's
    shape the manager is built with: a cookie with no value is one being
    cleared, which a browser answers by dropping what it holds.

    Attributes:
        name: The cookie's name.
        value: What the cookie is set to; ``None`` to clear it.
        expires: When the browser stops keeping the cookie; a cleared one
            carries none — clearing dates it behind now on its own.
        path: The path the cookie is sent on.
        domain: The domain the cookie is sent to; this host alone when
            ``None``.
        secure: Whether the cookie travels over https only.
        samesite: The cookie's cross-site rule: ``"lax"``, ``"strict"`` or
            ``"none"``.
    """

    name: str
    value: str | None = None
    expires: datetime | None = None
    path: str = "/"
    domain: str | None = None
    secure: bool = True
    samesite: str = "lax"

    def header_value(self) -> str:
        """Return the value a ``Set-Cookie`` header carries for this cookie.

        Always out of the scripts a page runs: nothing in a page has any use
        for the cookie, and a script that could read it could copy it.
        """
        if self.value is None:
            return cleared_cookie_header_value(
                self.name,
                path=self.path,
                domain=self.domain,
                secure=self.secure,
                httponly=True,
                samesite=self.samesite,
            )
        return cookie_header_value(
            self.name,
            self.value,
            expires=self.expires,
            path=self.path,
            domain=self.domain,
            secure=self.secure,
            httponly=True,
            samesite=self.samesite,
        )

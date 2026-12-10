"""Where each passkey route lives by default, and what it is called.

Two things read these: the route loader, which contributes each route at its
default path under its name, and an application building a URL to one by name.
A page finds a route by the endpoint it calls instead — an identity no move or
rename in a routes file changes — so what it links to is always what is served.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "LIST_PATH",
    "REGISTRATION_OPTIONS_PATH",
    "REGISTRATION_RESULT_PATH",
    "REMOVE_PATH",
    "RENAME_PATH",
    "ROUTE_NAMES",
]

#: Where a signed-in user's passkeys are listed: beside the page an application
#: renders at ``/account/passkeys``, never at it.
LIST_PATH: Final = "/account/passkeys/list"

#: Where a registration's options are asked for.
REGISTRATION_OPTIONS_PATH: Final = "/account/passkeys/options"

#: Where the browser's response to them is posted.
REGISTRATION_RESULT_PATH: Final = "/account/passkeys/register"

#: Where a passkey is given a name.
RENAME_PATH: Final = "/account/passkeys/rename"

#: Where a passkey is removed.
REMOVE_PATH: Final = "/account/passkeys/remove"

#: What each route is called, so an application can build a URL to one.
#: Read-only: several modules read it and none owns it, so none may change what
#: the others see.
ROUTE_NAMES: Final[Mapping[str, str]] = MappingProxyType(
    {
        LIST_PATH: "webauthn_passkey_list",
        REGISTRATION_OPTIONS_PATH: "webauthn_registration_options",
        REGISTRATION_RESULT_PATH: "webauthn_registration_result",
        RENAME_PATH: "webauthn_passkey_rename",
        REMOVE_PATH: "webauthn_passkey_remove",
    },
)

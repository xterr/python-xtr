"""The passkey routes, contributed to the application's routes files.

- :func:`webauthn_enrollment_routes` — resource ``"webauthn_enrollment"``: the
  routes a signed-in user registers, lists, renames and removes passkeys
  through, behind a rule of their own (``^/account/passkeys``,
  ``IS_AUTHENTICATED_FULLY``).

The endpoints live in :mod:`._endpoints`; a page finds each route by the
endpoint it calls — :func:`xtr_http_kernel.routing.paths_by_endpoint` — so it
links to it wherever a routes file puts it.
"""

from __future__ import annotations

from ._endpoints import (
    passkey_list,
    passkey_remove,
    passkey_rename,
    registration_options,
    registration_result,
    webauthn_enrollment_routes,
)

__all__ = [
    "passkey_list",
    "passkey_remove",
    "passkey_rename",
    "registration_options",
    "registration_result",
    "webauthn_enrollment_routes",
]

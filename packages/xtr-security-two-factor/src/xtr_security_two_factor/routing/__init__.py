"""The step's own routes, contributed to the application's routes files.

- :func:`two_factor_routes` — resource ``"two_factor"``: the routes a pending
  sign-in reaches, behind the code form's access rule (``^/2fa``) — asking
  for the emailed code again.
- :func:`two_factor_enrollment_routes` — resource ``"two_factor_enrollment"``:
  the routes a signed-in user manages their factors through, behind a rule of
  their own (``^/account/two-factor``, ``IS_AUTHENTICATED_FULLY``).

The endpoints live in :mod:`._endpoints`; a page finds each route by the
endpoint it calls — :func:`xtr_http_kernel.routing.paths_by_endpoint` — so it
links to it wherever a routes file puts it.
"""

from __future__ import annotations

from ._endpoints import (
    backup_codes_generate,
    email_begin,
    email_confirm,
    email_enrollment_resend,
    email_remove,
    email_resend,
    enrollment_status,
    totp_begin,
    totp_confirm,
    totp_remove,
    two_factor_enrollment_routes,
    two_factor_routes,
)

__all__ = [
    "backup_codes_generate",
    "email_begin",
    "email_confirm",
    "email_enrollment_resend",
    "email_remove",
    "email_resend",
    "enrollment_status",
    "totp_begin",
    "totp_confirm",
    "totp_remove",
    "two_factor_enrollment_routes",
    "two_factor_routes",
]

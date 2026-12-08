"""The step's own routes, contributed to the application's routes files.

- :func:`two_factor_routes` — resource ``"two_factor"``: the routes a pending
  sign-in reaches, behind the code form's access rule (``^/2fa``) — asking
  for the emailed code again.

The endpoints live in :mod:`._endpoints`; a page finds each route by the
endpoint it calls — :func:`xtr_http_kernel.routing.paths_by_endpoint` — so it
links to it wherever a routes file puts it.
"""

from __future__ import annotations

from ._endpoints import email_resend, two_factor_routes

__all__ = ["email_resend", "two_factor_routes"]

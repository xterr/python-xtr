"""Where this application serves the second step's own routes.

This file is what registers them: routing is never imported automatically, and deleting it
takes every route down — the sign-in pages stay, asking for a code nothing checks. The routes
asking for an emailed code again (`/2fa/email/resend`) sit under the code form's path, behind
its access rule (`IS_AUTHENTICATED_2FA_IN_PROGRESS`); the enrolment routes sit under
`/account/two-factor`, behind `IS_AUTHENTICATED_FULLY` and the step's own recency rule. None is
served at `/account/two-factor` itself — the status is at `/account/two-factor/status` — and
the step answers them in JSON, so this application drives them from its pages' script rather
than rendering an enrolment page beside them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["two_factor"]


@as_routes
def two_factor(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the step's routes at their default paths."""
    app.include_router(resources["two_factor"])
    # The enrolment routes, at their default paths under /account/two-factor.
    # To leave one out this deployment does not want, filter the resource before
    # including it — enrollment.routes kept but the routes whose .name it drops.
    # To serve them elsewhere, include with a prefix instead — and move the
    # access rule with them — as config/routes/webhook.py shows.
    app.include_router(resources["two_factor_enrollment"])

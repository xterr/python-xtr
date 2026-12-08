"""The fixture's routes file: the step's own routes, at their default paths.

One environment leaves the route sending a code again out, filtering it by its
name as the recipe's routes file shows.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import when, when_not
from xtr_http_kernel.routing.decorator import as_routes

from .config import EMAIL_WITHOUT_RESEND_ENV

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["two_factor", "two_factor_without_the_resend"]


@as_routes
@when_not(EMAIL_WITHOUT_RESEND_ENV)
def two_factor(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the step's own routes, as the recipe's routes file does."""
    app.include_router(resources["two_factor"])
    app.include_router(resources["two_factor_enrollment"])


@as_routes
@when(EMAIL_WITHOUT_RESEND_ENV)
def two_factor_without_the_resend(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the step's own routes but the one sending a code again."""
    sign_in = resources["two_factor"]
    sign_in.routes = [
        route
        for route in sign_in.routes
        if getattr(route, "name", None) != "two_factor_email_resend"
    ]
    app.include_router(sign_in)
    app.include_router(resources["two_factor_enrollment"])

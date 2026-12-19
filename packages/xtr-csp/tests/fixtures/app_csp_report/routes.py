"""The application's routes file: what registers the report endpoint."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI


@as_routes
def csp_report(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the endpoint at its constant path."""
    app.include_router(resources["csp_report"])

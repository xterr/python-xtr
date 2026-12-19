"""Where browsers report what breached the content security policy: ``POST /_csp/report``.

This file is what registers the endpoint: routing is never imported automatically, and
deleting it leaves every report the policy asks for unanswered. It is included with no
prefix, because ``config/packages/csp.py`` writes that very path into every policy a page is
sent: moving it would only send the reports nowhere.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_kernel.routing.decorator import as_routes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fastapi import APIRouter, FastAPI

__all__ = ["csp"]


@as_routes
def csp(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    """Serve the violation report endpoint at the path every policy names."""
    app.include_router(resources["csp_report"])

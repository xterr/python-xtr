from __future__ import annotations

from fastapi import APIRouter
from fastapi.routing import APIRoute
from xtr_http_kernel.routing.decorator import route_resources_of

from xtr_csp.routing import csp_report_routes


def test_it_is_imported_as_csp_report() -> None:
    assert route_resources_of(csp_report_routes) == ("csp_report",)


def test_it_registers_the_one_endpoint_reports_are_posted_to_under_its_name() -> None:
    router = APIRouter()
    csp_report_routes(router)

    (registered,) = (route for route in router.routes if isinstance(route, APIRoute))
    assert (registered.name, registered.path, registered.methods) == (
        "csp_report",
        "/_csp/report",
        {"POST"},
    )

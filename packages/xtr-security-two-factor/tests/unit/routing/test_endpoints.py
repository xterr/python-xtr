"""The endpoints of the step's own routes, and the resources registering them."""

from __future__ import annotations

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from starlette.requests import Request
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_kernel.routing import paths_by_endpoint
from xtr_http_kernel.routing.decorator import route_resources_of
from xtr_security_csrf import CsrfTokenManagerInterface

from tests.support.emails import sending
from tests.support.sign_in import a_request
from tests.support.wiring import an_empty_locator
from xtr_security_two_factor.controller.email_code_resend_controller import (
    EmailCodeResendController,
)
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.routing import email_resend, two_factor_routes

pytestmark = pytest.mark.anyio


def _routes() -> list[APIRoute]:
    router = APIRouter()
    two_factor_routes(router)
    return [route for route in router.routes if isinstance(route, APIRoute)]


def test_the_resource_is_the_steps() -> None:
    assert route_resources_of(two_factor_routes) == ("two_factor",)


def test_the_resend_answers_post_alone_at_its_default_path_under_its_name() -> None:
    [route] = _routes()

    assert (route.path, route.methods, route.name, route.endpoint) == (
        "/2fa/email/resend",
        {"POST"},
        "two_factor_email_resend",
        email_resend,
    )


def test_the_route_is_found_by_its_endpoint_once_moved_and_renamed() -> None:
    router = APIRouter()
    two_factor_routes(router)
    for route in router.routes:
        if isinstance(route, APIRoute):
            route.name = f"shop_{route.name}"
    app = FastAPI()
    app.include_router(router, prefix="/account/sign-in")

    assert paths_by_endpoint(app.routes)[email_resend] == "/account/sign-in/2fa/email/resend"


async def test_the_endpoint_hands_the_controller_the_request_with_its_state_bag() -> None:
    sent = sending()
    controller = EmailCodeResendController(
        an_empty_locator(EmailCodeResender),
        an_empty_locator(CsrfTokenManagerInterface),
        sent.clock,
        enabled=False,
    )
    connection = Request({"type": "http", "method": "POST", "path": "/", "state": {}})

    answered = await email_resend(
        controller,
        a_request(),
        ResponseFactory().create_response(),
        connection,
    )

    assert answered.get_status_code() == 404

"""The endpoints of the step's own routes, and the resources registering them."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from starlette.requests import Request
from xtr_event_dispatcher import EventDispatcher
from xtr_http_kernel.bridge import ResponseFactory
from xtr_http_kernel.routing import paths_by_endpoint
from xtr_http_kernel.routing.decorator import route_resources_of
from xtr_security_csrf import CsrfTokenManagerInterface

from tests.support.emails import sending
from tests.support.enrollments import Enrolling
from tests.support.sign_in import a_request
from tests.support.wiring import an_empty_locator
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.controller import (
    BackupCodeEnrollmentController,
    EmailCodeResendController,
    EmailEnrollmentController,
    EnrollmentStatusController,
    TotpEnrollmentController,
)
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.routing import (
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
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_http_kernel.bridge import Response

pytestmark = pytest.mark.anyio


def _routes(fill: Callable[[APIRouter], None] = two_factor_routes) -> list[APIRoute]:
    router = APIRouter()
    fill(router)
    return [route for route in router.routes if isinstance(route, APIRoute)]


def _connection() -> Request:
    return Request({"type": "http", "method": "POST", "path": "/", "state": {}})


def test_the_resources_are_the_steps() -> None:
    assert route_resources_of(two_factor_routes) == ("two_factor",)
    assert route_resources_of(two_factor_enrollment_routes) == ("two_factor_enrollment",)


def test_the_resend_answers_post_alone_at_its_default_path_under_its_name() -> None:
    [route] = _routes()

    assert (route.path, route.methods, route.name, route.endpoint) == (
        "/2fa/email/resend",
        {"POST"},
        "two_factor_email_resend",
        email_resend,
    )


def test_the_enrolment_routes_answer_at_their_default_paths_under_their_names() -> None:
    mounted = {
        route.name: (route.path, tuple(sorted(route.methods or ())))
        for route in _routes(two_factor_enrollment_routes)
    }

    assert mounted == {
        "two_factor_enrollment_status": ("/account/two-factor/status", ("GET",)),
        "two_factor_totp_begin": ("/account/two-factor/totp", ("POST",)),
        "two_factor_totp_confirm": ("/account/two-factor/totp/confirm", ("POST",)),
        "two_factor_totp_remove": ("/account/two-factor/totp/remove", ("POST",)),
        "two_factor_backup_codes_generate": ("/account/two-factor/backup-codes", ("POST",)),
        "two_factor_email_begin": ("/account/two-factor/email", ("POST",)),
        "two_factor_email_confirm": ("/account/two-factor/email/confirm", ("POST",)),
        "two_factor_email_enrollment_resend": ("/account/two-factor/email/resend", ("POST",)),
        "two_factor_email_remove": ("/account/two-factor/email/remove", ("POST",)),
    }


def test_every_operation_is_described_under_an_identifier_of_its_own() -> None:
    routes = [*_routes(two_factor_routes), *_routes(two_factor_enrollment_routes)]
    identifiers = [route.unique_id for route in routes]

    assert len(identifiers) == len(set(identifiers))


def test_the_route_is_found_by_its_endpoint_once_moved_and_renamed() -> None:
    router = APIRouter()
    two_factor_routes(router)
    for route in router.routes:
        if isinstance(route, APIRoute):
            route.name = f"shop_{route.name}"
    app = FastAPI()
    app.include_router(router, prefix="/account/sign-in")

    assert paths_by_endpoint(app.routes)[email_resend] == "/account/sign-in/2fa/email/resend"


async def test_the_resend_hands_the_controller_the_request_with_its_state_bag() -> None:
    sent = sending()
    controller = EmailCodeResendController(
        an_empty_locator(EmailCodeResender),
        an_empty_locator(CsrfTokenManagerInterface),
        sent.clock,
        enabled=False,
    )

    answered = await email_resend(
        controller,
        a_request(),
        ResponseFactory().create_response(),
        _connection(),
    )

    assert answered.get_status_code() == 404


def _enrolment_endpoints() -> list[Callable[..., Awaitable[Response]]]:
    """Return every enrolment endpoint, bound to its controller with the routes off."""
    guard, dispatcher = Enrolling().guard(), EventDispatcher()
    status = EnrollmentStatusController(guard, enabled=False)
    totp = TotpEnrollmentController(
        guard,
        an_empty_locator(TotpEnrollment),
        dispatcher,
        enabled=False,
    )
    backup = BackupCodeEnrollmentController(
        guard,
        an_empty_locator(BackupCodeManagerInterface),
        dispatcher,
        enabled=False,
    )
    email = EmailEnrollmentController(
        guard,
        an_empty_locator(EmailEnrollment),
        dispatcher,
        enabled=False,
    )

    def bound(
        endpoint: Callable[..., Awaitable[Response]],
        controller: object,
    ) -> Callable[..., Awaitable[Response]]:
        async def call(request: object, response: object, connection: object) -> Response:
            return await endpoint(controller, request, response, connection)

        return call

    return [
        bound(enrollment_status, status),
        bound(totp_begin, totp),
        bound(totp_confirm, totp),
        bound(totp_remove, totp),
        bound(backup_codes_generate, backup),
        bound(email_begin, email),
        bound(email_confirm, email),
        bound(email_enrollment_resend, email),
        bound(email_remove, email),
    ]


@pytest.mark.parametrize("index", range(9))
async def test_each_enrolment_endpoint_hands_its_controller_the_request(index: int) -> None:
    endpoint = _enrolment_endpoints()[index]

    answered = await endpoint(a_request(), ResponseFactory().create_response(), _connection())

    assert answered.get_status_code() == 404

"""The marker that injects what an enrolment page is rendered from."""

from __future__ import annotations

import pytest
from fastapi import APIRouter, FastAPI, Response
from fastapi.params import Depends as DependsParam
from starlette.requests import Request
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.encryption import KEY
from tests.support.enrollments import Enrolling
from tests.support.sign_in import a_request
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.controller._enrollment_page import EnrollmentPage
from xtr_security_two_factor.decorator.two_factor_enrollment_form import TwoFactorEnrollmentForm
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.enrollment._enrollment_results import EnrollmentResult, keep_result
from xtr_security_two_factor.routing import two_factor_enrollment_routes
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

pytestmark = pytest.mark.anyio


def _page(enrolling: Enrolling) -> EnrollmentPage:
    enrollment = TotpEnrollment(
        enrolling.totp_credentials,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=enrolling.clock),
        enrolling.event_dispatcher,
        clock=enrolling.clock,
    )
    return EnrollmentPage(
        enrolling.guard(),
        OneServiceLocator(enrollment).as_locator(),
        enrolling.clock,
        enabled=True,
    )


def _connection(enrolling: Enrolling, app: FastAPI | None = None) -> Request:
    bag: dict[str, object] = {}
    security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = enrolling.session
    scope: dict[str, object] = {"type": "http", "method": "GET", "path": "/", "state": bag}
    if app is not None:
        scope["app"] = app
    return Request(scope)


def test_the_marker_is_a_dependency_of_the_route() -> None:
    assert isinstance(TwoFactorEnrollmentForm(), DependsParam)


async def test_every_route_is_found_wherever_the_routes_file_put_it() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    router = APIRouter()
    two_factor_enrollment_routes(router)
    app = FastAPI()
    app.include_router(router, prefix="/me")

    context = await TwoFactorEnrollmentForm()._resolve(
        _connection(enrolling, app),
        Response(),
        a_request("/me/factors"),
        _page(enrolling),
    )

    assert context.paths["two_factor_totp_begin"] == "/me/account/two-factor/totp"
    assert context.paths["two_factor_enrollment_status"] == "/me/account/two-factor/status"


async def test_a_route_no_routes_file_includes_is_found_nowhere() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    context = await TwoFactorEnrollmentForm()._resolve(
        _connection(enrolling),
        Response(),
        a_request("/factors"),
        _page(enrolling),
    )

    assert context.paths["two_factor_email_begin"] is None


async def test_a_page_shown_a_secret_is_kept_out_of_every_cache() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    await keep_result(enrolling.session, EnrollmentResult("b", backup_codes=("x",)))
    response = Response()

    context = await TwoFactorEnrollmentForm()._resolve(
        _connection(enrolling),
        response,
        a_request("/factors"),
        _page(enrolling),
    )

    assert context.backup_codes == ("x",)
    assert response.headers["cache-control"] == "no-store"


async def test_a_page_shown_no_secret_is_left_to_the_application() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    response = Response()

    _ = await TwoFactorEnrollmentForm()._resolve(
        _connection(enrolling),
        response,
        a_request("/factors"),
        _page(enrolling),
    )

    assert "cache-control" not in response.headers

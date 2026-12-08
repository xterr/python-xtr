"""The endpoint a signed-in user reads which second factors they hold at."""

from __future__ import annotations

import json

import pytest
from xtr_security_core.exception import AccessDeniedError

from tests.support.enrollments import Enrolling, a_response
from tests.support.models import EARLIER, an_email_credential
from xtr_security_two_factor.controller.enrollment_status_controller import (
    EnrollmentStatusController,
)

pytestmark = pytest.mark.anyio


async def test_the_factors_held_are_told_in_json() -> None:
    enrolling = Enrolling()
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))
    _ = enrolling.signed_in()
    controller = EnrollmentStatusController(enrolling.guard(), enabled=True)

    answered = await controller.index_action(await enrolling.request(), a_response())

    assert answered.get_status_code() == 200
    assert answered.get_header_line("Cache-Control") == "no-store"
    assert json.loads(await answered.get_body().get_contents()) == {
        "totp": {"confirmed": False, "pending": False},
        "backup_codes": {"remaining": 0},
        "email": {"recipient": "a***@e***.com", "pending": None},
    }


async def test_with_the_routes_off_it_is_not_found() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    controller = EnrollmentStatusController(enrolling.guard(), enabled=False)

    answered = await controller.index_action(await enrolling.request(), a_response())

    assert answered.get_status_code() == 404


async def test_on_a_firewall_running_no_step_it_is_not_found() -> None:
    enrolling = Enrolling(firewall=None)
    _ = enrolling.signed_in()
    controller = EnrollmentStatusController(enrolling.guard(), enabled=True)

    answered = await controller.index_action(await enrolling.request(), a_response())

    assert answered.get_status_code() == 404


async def test_a_sign_in_not_finished_is_denied() -> None:
    enrolling = Enrolling()
    controller = EnrollmentStatusController(enrolling.guard(), enabled=True)

    with pytest.raises(AccessDeniedError):
        _ = await controller.index_action(await enrolling.request(), a_response())


def test_its_reading_names_whether_the_routes_serve() -> None:
    controller = EnrollmentStatusController(Enrolling().guard(), enabled=True)

    assert repr(controller) == "EnrollmentStatusController(enabled=True)"

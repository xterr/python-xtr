"""The endpoint a signed-in user is issued a fresh set of backup codes at."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response
from xtr_password_hasher import PlaintextPasswordHasher
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.enrollments import PAGE, Enrolling, a_response
from tests.support.submissions import FORM
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.controller.backup_code_enrollment_controller import (
    BackupCodeEnrollmentController,
)
from xtr_security_two_factor.enrollment._enrollment_results import take_result
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent

pytestmark = pytest.mark.anyio


def _controller(enrolling: Enrolling, *, enabled: bool = True) -> BackupCodeEnrollmentController:
    manager = BackupCodeManager(
        enrolling.backup_codes,
        PlaintextPasswordHasher(),
        enrolling.event_dispatcher,
        count=3,
        clock=enrolling.clock,
    )
    return BackupCodeEnrollmentController(
        enrolling.guard(),
        OneServiceLocator[BackupCodeManagerInterface](manager).as_locator(),
        enrolling.event_dispatcher,
        enabled=enabled,
    )


def _announcing(*event_classes: type) -> tuple[Enrolling, Announcements]:
    announcements = Announcements(*event_classes)
    return Enrolling(event_dispatcher=announcements.dispatcher), announcements


async def _document(answered: Response) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(await answered.get_body().get_contents()))


async def test_a_client_speaking_json_is_issued_the_codes_and_the_issue_announced() -> None:
    enrolling, announcements = _announcing(TwoFactorEnrolledEvent)
    _ = enrolling.signed_in()

    issued = await _controller(enrolling).generate_action(
        await enrolling.request(),
        a_response(),
    )

    assert issued.get_status_code() == 201
    assert issued.get_header_line("Cache-Control") == "no-store"
    assert len(cast("list[str]", (await _document(issued))["codes"])) == 3
    events = cast("list[TwoFactorEnrolledEvent]", announcements.events)
    assert [event.get_provider() for event in events] == ["backup_codes"]


async def test_a_form_finds_the_codes_on_the_page_for_a_while() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    issued = await _controller(enrolling).generate_action(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
    )

    result = await take_result(enrolling.session, int(enrolling.clock.now().timestamp()))
    assert issued.get_header_line("Location") == PAGE
    assert result is not None
    assert len(result.backup_codes) == 3


async def test_with_the_codes_or_the_routes_off_it_is_not_found() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    answered = await _controller(enrolling, enabled=False).generate_action(
        await enrolling.request(),
        a_response(),
    )

    assert answered.get_status_code() == 404


def test_its_reading_names_whether_codes_are_issued_here() -> None:
    assert repr(_controller(Enrolling())) == "BackupCodeEnrollmentController(enabled=True)"


async def test_a_fresh_set_is_announced_enrolled_on_the_shared_event_before_its_own() -> None:
    enrolling, announcements = _announcing(TwoFactorEnrolledEvent, FactorChangedEvent)
    _ = enrolling.signed_in()

    _ = await _controller(enrolling).generate_action(
        await enrolling.request(),
        a_response(),
    )

    assert announcements.kinds() == [FactorChangedEvent, TwoFactorEnrolledEvent]
    changed = cast("FactorChangedEvent", announcements.events[0])
    assert (changed.get_realm(), changed.get_kind(), changed.get_change()) == (
        "default",
        "backup_codes",
        "enrolled",
    )

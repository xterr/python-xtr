"""The endpoints a signed-in user enrols, confirms and removes an authenticator app at."""

from __future__ import annotations

import base64
import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.encryption import KEY
from tests.support.enrollments import PAGE, Enrolling, a_response
from tests.support.models import EARLIER, a_backup_code, a_totp_credential
from tests.support.submissions import FORM
from tests.support.totp import code_at
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.controller.totp_enrollment_controller import (
    TotpEnrollmentController,
)
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.enrollment._enrollment_results import EnrollmentResult, take_result
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

pytestmark = pytest.mark.anyio


def _controller(enrolling: Enrolling, *, enabled: bool = True) -> TotpEnrollmentController:
    enrollment = TotpEnrollment(
        enrolling.totp_credentials,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=enrolling.clock),
        enrolling.event_dispatcher,
        clock=enrolling.clock,
    )
    return TotpEnrollmentController(
        enrolling.guard(),
        OneServiceLocator(enrollment).as_locator(),
        enrolling.event_dispatcher,
        enabled=enabled,
    )


def _announcing(*event_classes: type) -> tuple[Enrolling, Announcements]:
    announcements = Announcements(*event_classes)
    return Enrolling(event_dispatcher=announcements.dispatcher), announcements


async def _document(answered: Response) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(await answered.get_body().get_contents()))


async def _begun(enrolling: Enrolling, controller: TotpEnrollmentController) -> bytes:
    begun = await controller.begin_action(await enrolling.request(), a_response())
    secret = cast("str", (await _document(begun))["secret"])
    return base64.b32decode(secret + "=" * (-len(secret) % 8))


async def test_beginning_in_json_answers_what_to_show_and_keeps_no_copy() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    begun = await _controller(enrolling).begin_action(await enrolling.request(), a_response())

    assert begun.get_status_code() == 201
    assert cast("str", (await _document(begun))["provisioning_uri"]).startswith("otpauth://")
    assert await take_result(enrolling.session, 0) is None


async def test_beginning_by_a_form_keeps_only_that_it_began() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    begun = await _controller(enrolling).begin_action(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
    )

    assert begun.get_header_line("Location") == PAGE
    assert await take_result(enrolling.session, 0) == EnrollmentResult(
        "two_factor_totp_begin",
        outcome="begun",
    )


async def test_confirming_with_the_apps_code_records_a_second_factor_and_announces_it() -> None:
    enrolling, announcements = _announcing(TwoFactorEnrolledEvent)
    token = enrolling.signed_in()
    controller = _controller(enrolling)
    secret = await _begun(enrolling, controller)

    confirmed = await controller.confirm_action(
        await enrolling.request(fields={"code": code_at(enrolling.clock.now(), secret)}),
        a_response(),
    )

    assert await _document(confirmed) == {"status": "confirmed"}
    assert "otp" in token.get_authentication_proofs()
    events = cast("list[TwoFactorEnrolledEvent]", announcements.events)
    assert [(event.get_provider(), event.get_realm()) for event in events] == [
        ("totp", "default"),
    ]


@pytest.mark.parametrize("fields", [{"code": "000000"}, {}], ids=["wrong", "missing"])
async def test_a_code_that_is_not_the_apps_confirms_nothing(fields: dict[str, object]) -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    controller = _controller(enrolling)
    _ = await _begun(enrolling, controller)

    refused = await controller.confirm_action(await enrolling.request(fields=fields), a_response())

    assert refused.get_status_code() == 422
    assert (await _document(refused))["error"] == "invalid_code"


async def test_a_code_past_the_accounts_limit_is_refused_with_the_wait() -> None:
    enrolling = Enrolling()
    enrolling.counting_codes(1)
    _ = enrolling.signed_in()
    controller = _controller(enrolling)
    _ = await _begun(enrolling, controller)
    _ = await controller.confirm_action(
        await enrolling.request(fields={"code": "000000"}),
        a_response(),
    )

    refused = await controller.confirm_action(
        await enrolling.request(fields={"code": "000000"}),
        a_response(),
    )

    assert refused.get_status_code() == 429
    assert cast("int", (await _document(refused))["retry_after"]) > 0


async def test_removing_the_last_factor_takes_the_backup_codes_and_is_announced() -> None:
    enrolling, announcements = _announcing(TwoFactorRemovedEvent, FactorChangedEvent)
    now = int(enrolling.clock.now().timestamp())
    _ = enrolling.signed_in({"pwd": now, "otp": now})
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    await enrolling.backup_codes.replace_all("default", "ada", [a_backup_code()])

    removed = await _controller(enrolling).remove_action(
        await enrolling.request(),
        a_response(),
    )

    assert await _document(removed) == {"status": "removed"}
    assert not await enrolling.backup_codes.find_unused("default", "ada")
    assert announcements.kinds() == [FactorChangedEvent, FactorChangedEvent, TwoFactorRemovedEvent]
    changes = cast("list[FactorChangedEvent]", announcements.events[:2])
    assert [(changed.get_kind(), changed.get_change()) for changed in changes] == [
        ("totp", "removed"),
        ("backup_codes", "removed"),
    ]


async def test_removing_an_app_never_enrolled_is_refused() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    refused = await _controller(enrolling).remove_action(await enrolling.request(), a_response())

    assert refused.get_status_code() == 409
    assert (await _document(refused))["error"] == "not_enrolled"


@pytest.mark.parametrize("action", ["begin_action", "confirm_action", "remove_action"])
async def test_with_the_app_or_the_routes_off_every_action_is_not_found(action: str) -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    controller = _controller(enrolling, enabled=False)
    actions = {
        "begin_action": controller.begin_action,
        "confirm_action": controller.confirm_action,
        "remove_action": controller.remove_action,
    }

    answered = await actions[action](await enrolling.request(), a_response())

    assert answered.get_status_code() == 404


def test_its_reading_names_whether_apps_are_enrolled_here() -> None:
    assert repr(_controller(Enrolling(), enabled=True)) == "TotpEnrollmentController(enabled=True)"


async def test_confirming_announces_the_app_on_the_shared_event_before_its_own() -> None:
    enrolling, announcements = _announcing(TwoFactorEnrolledEvent, FactorChangedEvent)
    _ = enrolling.signed_in()
    controller = _controller(enrolling)
    secret = await _begun(enrolling, controller)

    _ = await controller.confirm_action(
        await enrolling.request(fields={"code": code_at(enrolling.clock.now(), secret)}),
        a_response(),
    )

    assert announcements.kinds() == [FactorChangedEvent, TwoFactorEnrolledEvent]
    changed = cast("FactorChangedEvent", announcements.events[0])
    assert (
        changed.get_realm(),
        changed.get_kind(),
        changed.get_change(),
        changed.get_notice_recipient(),
    ) == ("default", "totp", "enrolled", None)


async def test_removing_announces_the_app_on_the_shared_event_before_its_own() -> None:
    enrolling, announcements = _announcing(TwoFactorRemovedEvent, FactorChangedEvent)
    now = int(enrolling.clock.now().timestamp())
    _ = enrolling.signed_in({"pwd": now, "otp": now})
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))

    _ = await _controller(enrolling).remove_action(
        await enrolling.request(),
        a_response(),
    )

    assert announcements.kinds() == [FactorChangedEvent, TwoFactorRemovedEvent]
    changed = cast("FactorChangedEvent", announcements.events[0])
    assert (changed.get_kind(), changed.get_change(), changed.get_notice_recipient()) == (
        "totp",
        "removed",
        None,
    )

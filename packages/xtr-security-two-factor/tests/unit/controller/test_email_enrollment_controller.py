"""The endpoints a signed-in user enrols, confirms and removes an email address at."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_kernel.bridge import Response
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.emails import Sending, sending
from tests.support.enrollments import PAGE, Enrolling, a_response
from tests.support.models import EARLIER, an_email_credential
from tests.support.submissions import FORM
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.controller.email_enrollment_controller import (
    EmailEnrollmentController,
)
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.enrollment._enrollment_results import EnrollmentResult, take_result
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent

pytestmark = pytest.mark.anyio


def _controller(
    enrolling: Enrolling,
    sent: Sending,
    *,
    enabled: bool = True,
) -> EmailEnrollmentController:
    enrollment = EmailEnrollment(
        enrolling.email_credentials,
        sent.codes,
        sent.hasher,
        sent.generator(),
        enrolling.event_dispatcher,
        clock=sent.clock,
    )
    return EmailEnrollmentController(
        enrolling.guard(),
        OneServiceLocator(enrollment).as_locator(),
        enrolling.event_dispatcher,
        enabled=enabled,
    )


def _enrolling(announcements: Announcements | None = None) -> tuple[Enrolling, Sending]:
    sent = sending()
    enrolling = Enrolling(
        clock=sent.clock,
        event_dispatcher=(announcements or Announcements()).dispatcher,
    )
    now = int(sent.clock.now().timestamp())
    _ = enrolling.signed_in({"pwd": now, "otp": now})
    return enrolling, sent


async def _document(answered: Response) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(await answered.get_body().get_contents()))


def _code_to(sent: Sending, recipient: str) -> str:
    return next(mail.code for mail in reversed(sent.mailer.sent) if mail.recipient == recipient)


async def test_beginning_sends_the_address_a_code() -> None:
    enrolling, sent = _enrolling()

    begun = await _controller(enrolling, sent).begin_action(
        await enrolling.request(fields={"email": "jane@example.com"}),
        a_response(),
    )

    assert begun.get_status_code() == 202
    assert [mail.recipient for mail in sent.mailer.sent] == ["jane@example.com"]


@pytest.mark.parametrize("fields", [{"email": "jane"}, {}], ids=["no-address", "missing"])
async def test_an_address_that_is_none_is_refused(fields: dict[str, object]) -> None:
    enrolling, sent = _enrolling()

    refused = await _controller(enrolling, sent).begin_action(
        await enrolling.request(fields=fields),
        a_response(),
    )

    assert refused.get_status_code() == 422
    assert (await _document(refused))["error"] == "invalid_address"


async def test_a_code_the_mailer_could_not_send_is_told() -> None:
    enrolling, sent = _enrolling()
    sent.mailer.refusing = True

    refused = await _controller(enrolling, sent).begin_action(
        await enrolling.request(fields={"email": "jane@example.com"}),
        a_response(),
    )

    assert refused.get_status_code() == 503
    assert (await _document(refused))["error"] == "send_failed"


async def test_a_code_that_went_out_by_json_ends_the_failure_a_form_was_told() -> None:
    enrolling, sent = _enrolling()
    controller = _controller(enrolling, sent)
    sent.mailer.refusing = True
    _ = await controller.begin_action(
        await enrolling.request(
            media_type=FORM,
            fields={"email": "jane@example.com"},
            with_token=True,
        ),
        a_response(),
    )
    sent.mailer.refusing = False
    sent.clock.sleep(60)

    resent = await controller.resend_action(await enrolling.request(), a_response())

    assert resent.get_status_code() == 202
    assert await take_result(enrolling.session, 0) is None


async def test_the_code_sent_again_too_soon_is_told_the_wait() -> None:
    enrolling, sent = _enrolling()
    controller = _controller(enrolling, sent)
    _ = await controller.begin_action(
        await enrolling.request(fields={"email": "jane@example.com"}),
        a_response(),
    )

    refused = await controller.resend_action(await enrolling.request(), a_response())
    sent.clock.sleep(60)
    again = await controller.resend_action(await enrolling.request(), a_response())

    assert refused.get_status_code() == 429
    assert (await _document(refused))["retry_after"] == 60
    assert again.get_status_code() == 202


async def test_sending_again_with_nothing_begun_is_refused() -> None:
    enrolling, sent = _enrolling()

    refused = await _controller(enrolling, sent).resend_action(
        await enrolling.request(),
        a_response(),
    )

    assert refused.get_status_code() == 409


async def test_confirming_replaces_the_address_and_names_the_one_replaced() -> None:
    announcements = Announcements(TwoFactorEnrolledEvent)
    enrolling, sent = _enrolling(announcements)
    await enrolling.email_credentials.save(
        an_email_credential("old", recipient="old@example.com", confirmed_at=EARLIER),
    )
    controller = _controller(enrolling, sent)
    _ = await controller.begin_action(
        await enrolling.request(fields={"email": "new@example.com"}),
        a_response(),
    )

    confirmed = await controller.confirm_action(
        await enrolling.request(fields={"code": _code_to(sent, "new@example.com")}),
        a_response(),
    )

    events = cast("list[TwoFactorEnrolledEvent]", announcements.events)
    assert await _document(confirmed) == {"status": "confirmed"}
    assert [(event.get_provider(), event.get_replaced_recipient()) for event in events] == [
        ("email", "old@example.com"),
    ]


async def test_a_wrong_code_confirms_nothing() -> None:
    enrolling, sent = _enrolling()
    controller = _controller(enrolling, sent)
    _ = await controller.begin_action(
        await enrolling.request(fields={"email": "jane@example.com"}),
        a_response(),
    )

    refused = await controller.confirm_action(
        await enrolling.request(fields={"code": "000000x"}),
        a_response(),
    )

    assert refused.get_status_code() == 422


async def test_confirming_with_nothing_begun_is_refused() -> None:
    enrolling, sent = _enrolling()

    refused = await _controller(enrolling, sent).confirm_action(
        await enrolling.request(fields={"code": "123456"}),
        a_response(),
    )

    assert refused.get_status_code() == 409
    assert (await _document(refused))["error"] == "nothing_begun"


async def test_a_confirmation_past_the_accounts_limit_is_refused() -> None:
    enrolling, sent = _enrolling()
    enrolling.counting_codes(1)
    controller = _controller(enrolling, sent)
    _ = await controller.begin_action(
        await enrolling.request(fields={"email": "jane@example.com"}),
        a_response(),
    )
    _ = await controller.confirm_action(
        await enrolling.request(fields={"code": "000000"}),
        a_response(),
    )

    refused = await controller.confirm_action(
        await enrolling.request(fields={"code": _code_to(sent, "jane@example.com")}),
        a_response(),
    )

    assert refused.get_status_code() == 429


async def test_removing_names_the_address_removed() -> None:
    announcements = Announcements(TwoFactorRemovedEvent)
    enrolling, sent = _enrolling(announcements)
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))

    removed = await _controller(enrolling, sent).remove_action(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
    )

    events = cast("list[TwoFactorRemovedEvent]", announcements.events)
    assert removed.get_header_line("Location") == PAGE
    assert await take_result(enrolling.session, 0) == EnrollmentResult(
        "two_factor_email_remove",
        outcome="removed",
    )
    assert [event.get_removed_recipient() for event in events] == ["ada@example.com"]


async def test_removing_with_no_address_is_refused() -> None:
    enrolling, sent = _enrolling()

    refused = await _controller(enrolling, sent).remove_action(
        await enrolling.request(),
        a_response(),
    )

    assert refused.get_status_code() == 409


@pytest.mark.parametrize(
    "action",
    ["begin_action", "confirm_action", "resend_action", "remove_action"],
)
async def test_with_email_or_the_routes_off_every_action_is_not_found(action: str) -> None:
    enrolling, sent = _enrolling()
    controller = _controller(enrolling, sent, enabled=False)
    actions = {
        "begin_action": controller.begin_action,
        "confirm_action": controller.confirm_action,
        "resend_action": controller.resend_action,
        "remove_action": controller.remove_action,
    }

    answered = await actions[action](await enrolling.request(), a_response())

    assert answered.get_status_code() == 404


def test_its_reading_names_whether_addresses_are_enrolled_here() -> None:
    enrolling, sent = _enrolling()

    assert repr(_controller(enrolling, sent)) == "EmailEnrollmentController(enabled=True)"


async def test_confirming_announces_the_address_replaced_on_the_shared_event() -> None:
    announcements = Announcements(TwoFactorEnrolledEvent, FactorChangedEvent)
    enrolling, sent = _enrolling(announcements)
    await enrolling.email_credentials.save(
        an_email_credential("old", recipient="old@example.com", confirmed_at=EARLIER),
    )
    controller = _controller(enrolling, sent)
    _ = await controller.begin_action(
        await enrolling.request(fields={"email": "new@example.com"}),
        a_response(),
    )

    _ = await controller.confirm_action(
        await enrolling.request(fields={"code": _code_to(sent, "new@example.com")}),
        a_response(),
    )

    assert announcements.kinds() == [FactorChangedEvent, TwoFactorEnrolledEvent]
    changed = cast("FactorChangedEvent", announcements.events[0])
    assert (changed.get_kind(), changed.get_change(), changed.get_notice_recipient()) == (
        "email",
        "enrolled",
        "old@example.com",
    )


async def test_removing_announces_the_address_removed_on_the_shared_event() -> None:
    announcements = Announcements(TwoFactorRemovedEvent, FactorChangedEvent)
    enrolling, sent = _enrolling(announcements)
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))

    _ = await _controller(enrolling, sent).remove_action(
        await enrolling.request(),
        a_response(),
    )

    assert announcements.kinds() == [FactorChangedEvent, TwoFactorRemovedEvent]
    changed = cast("FactorChangedEvent", announcements.events[0])
    assert (changed.get_kind(), changed.get_change(), changed.get_notice_recipient()) == (
        "email",
        "removed",
        "ada@example.com",
    )

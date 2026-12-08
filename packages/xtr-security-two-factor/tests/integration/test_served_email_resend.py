"""Sending a pending sign-in's emailed code again, served through the step's own route.

The fixture's application sends codes by email in its ``email`` environment —
the code form carrying no forgery token — and in ``email_csrf``, where the
login form and the code form both carry one. Its routes file includes the
step's own routes at their default paths. Ada's address is confirmed before the
application is served; every email the mailer is handed is read back off the
event it announces.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import Clock, MockClock
from xtr_mailer.event import MessageEvents
from xtr_mime import Email

from tests.fixtures.two_factor_firewalls.config import (
    EMAIL_CSRF_ENV,
    EMAIL_ENV,
    EMAIL_WITHOUT_RESEND_ENV,
)
from tests.fixtures.two_factor_firewalls.listeners import EMAILS
from tests.support.emails import RecordingAuthCodeMailer
from tests.support.models import an_email_credential
from tests.support.served import (
    LOGIN_PATH,
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)
from xtr_security_two_factor import AuthCodeMailerInterface, EmailCredentialRepositoryInterface
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Hashable

    import httpx

pytestmark = pytest.mark.anyio

#: Where ada's codes are sent.
_ADDRESS: Final = "ada@example.com"

#: Where a pending sign-in asks for its code again.
_RESEND: Final = "/2fa/email/resend"

#: What the code is read out of an email's text by.
_CODE: Final = re.compile(r"\b(\d{6})\b")


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant, for a test to move."""
    return MockClock()


async def _overrides(
    clock: MockClock,
    **extra: object,
) -> dict[type | tuple[type, Hashable], object]:
    EMAILS.clear()
    addresses = EmailCredentialRepository()
    await addresses.save(an_email_credential(recipient=_ADDRESS, confirmed_at=clock.now()))
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: Clock(clock),
        EmailCredentialRepositoryInterface: addresses,
    }
    if "mailer" in extra:
        overrides[AuthCodeMailerInterface] = extra["mailer"]
    return overrides


@pytest.fixture
async def client(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the application sending codes by email, its code form carrying no token."""
    async with serving(served_application(EMAIL_ENV), await _overrides(clock)) as served:
        yield served


@pytest.fixture
async def guarded(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the application sending codes by email, both forms carrying a token."""
    app = served_application(EMAIL_CSRF_ENV, csrf=True)
    async with serving(app, await _overrides(clock)) as served:
        yield served


def _emailed_codes() -> list[str]:
    """Return the code each email sent so far carries, in order."""
    events = MessageEvents()
    for event in EMAILS:
        events.add(event)
    codes: list[str] = []
    for message in events.get_messages():
        found = _CODE.search(str(cast("Email", message).get_text_body()))
        assert found is not None
        codes.append(found.group(1))
    return codes


async def _code_form(client: httpx.AsyncClient) -> dict[str, object]:
    form = await client.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())


def _resend_of(form: dict[str, object]) -> dict[str, object]:
    return cast("dict[str, object]", form["resend"])


async def _pending(client: httpx.AsyncClient) -> dict[str, object]:
    """Sign ada in with her password, the code emailed as the form is shown; return the form."""
    _ = await log_in(client)
    return await _code_form(client)


async def _pending_with_tokens(client: httpx.AsyncClient) -> dict[str, object]:
    """Sign ada in with the login form's token; return the code form, its token with it."""
    login_page = await client.get(LOGIN_PATH)
    _ = await log_in(client, csrf_token=cast("str", login_page.json()["csrf_token"]))
    return await _code_form(client)


async def _resend_form(client: httpx.AsyncClient, form: dict[str, object]) -> httpx.Response:
    """Post the code form's button asking for the code again, its token with it."""
    return await client.post(_RESEND, data={"_csrf_token": cast("str", form["csrf_token"])})


# The page offering it


async def test_the_code_form_offers_the_route_with_the_address_masked(
    client: httpx.AsyncClient,
) -> None:
    resend = _resend_of(await _pending(client))

    assert resend["path"] == _RESEND
    assert resend["recipient"] == "a***@e***.com"
    assert _ADDRESS not in str(resend)


async def test_a_route_the_routes_file_left_out_is_offered_as_none(clock: MockClock) -> None:
    app = served_application(EMAIL_WITHOUT_RESEND_ENV)

    async with serving(app, await _overrides(clock)) as served:
        resend = _resend_of(await _pending(served))
        answered = await served.post(_RESEND, json={})

    assert resend["path"] is None
    assert answered.status_code in {404, 405}


# Asked from the form


async def test_a_form_asking_again_is_sent_back_to_the_form_and_told_once(
    guarded: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    form = await _pending_with_tokens(guarded)
    clock.sleep(61)

    answered = await _resend_form(guarded, form)
    shown = _resend_of(await _code_form(guarded))
    again = _resend_of(await _code_form(guarded))

    assert path_of(answered) == TWO_FACTOR_FORM_PATH
    assert answered.status_code == 303
    assert len(_emailed_codes()) == 2
    assert (shown["resent"], again["resent"]) == (True, False)


async def test_a_form_asking_again_too_soon_is_told_how_long_to_wait(
    guarded: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    form = await _pending_with_tokens(guarded)
    clock.sleep(20)

    answered = await _resend_form(guarded, form)
    shown = _resend_of(await _code_form(guarded))

    assert path_of(answered) == TWO_FACTOR_FORM_PATH
    assert len(_emailed_codes()) == 1
    assert (shown["resent"], shown["available_in"]) == (False, 40)


async def test_a_form_carrying_no_token_is_refused(guarded: httpx.AsyncClient) -> None:
    _ = await _pending_with_tokens(guarded)

    refused = await guarded.post(_RESEND, data={})

    assert refused.status_code == 403
    assert len(_emailed_codes()) == 1


async def test_a_form_is_refused_where_the_code_form_carries_no_token(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    form = await _pending(client)
    clock.sleep(61)

    refused = await client.post(_RESEND, data={"_csrf_token": "anything"})

    assert _resend_of(form)["csrf_token_id"] is None
    assert refused.status_code == 403
    assert len(_emailed_codes()) == 1


async def test_a_body_merely_naming_json_is_refused_without_a_token(
    guarded: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending_with_tokens(guarded)
    clock.sleep(61)

    refused = await guarded.post(
        _RESEND,
        content=b"{}",
        headers={"Content-Type": "text/plain; charset=json"},
    )

    assert refused.status_code == 403
    assert len(_emailed_codes()) == 1


# Asked in JSON


async def test_a_client_speaking_json_is_answered_accepted(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    clock.sleep(61)

    answered = await client.post(_RESEND, json={})

    assert answered.status_code == 202
    assert answered.json() == {"status": "sent"}
    assert answered.headers["cache-control"] == "no-store"
    assert len(_emailed_codes()) == 2


async def test_a_client_speaking_json_too_soon_is_told_when_to_ask_again(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    clock.sleep(15)

    answered = await client.post(_RESEND, json={})

    assert answered.status_code == 429
    assert answered.json()["retry_after"] == 45
    assert answered.headers["retry-after"] == "45"


async def test_the_sixth_code_in_an_hour_is_refused_with_the_wait(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    for _ in range(4):
        clock.sleep(61)
        assert (await client.post(_RESEND, json={})).status_code == 202
    clock.sleep(61)

    refused = await client.post(_RESEND, json={})

    assert refused.status_code == 429
    assert refused.json()["error"] == "too_soon"
    assert cast("int", refused.json()["retry_after"]) > 0
    assert len(_emailed_codes()) == 5


async def test_a_body_naming_another_user_is_ignored(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    clock.sleep(61)

    _ = await client.post(_RESEND, json={"user": "eve", "realm": "admin"})

    events = MessageEvents()
    for event in EMAILS:
        events.add(event)
    recipients = [
        address.get_address()
        for message in events.get_messages()
        for address in cast("Email", message).get_to()
    ]
    assert recipients == [_ADDRESS, _ADDRESS]


async def test_the_code_sent_again_works_and_the_one_before_is_spent(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    clock.sleep(61)
    _ = await client.post(_RESEND, json={})
    first, fresh = _emailed_codes()

    refused = await submit_code(client, first)
    finished = await submit_code(client, fresh)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/"


# Who may ask


async def test_a_request_with_no_pending_sign_in_is_denied(client: httpx.AsyncClient) -> None:
    denied = await client.post(_RESEND, json={})

    assert denied.status_code in {302, 401, 403}
    assert _emailed_codes() == []


async def test_a_finished_sign_in_cannot_ask(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _pending(client)
    _ = await submit_code(client, _emailed_codes()[-1])
    clock.sleep(61)

    denied = await client.post(_RESEND, json={})

    assert denied.status_code not in {202, 429}
    assert len(_emailed_codes()) == 1


async def test_with_email_off_the_route_answers_not_found() -> None:
    async with serving(served_application()) as served:
        _ = await log_in(served)
        _ = await served.get(TWO_FACTOR_FORM_PATH)

        answered = await served.post(_RESEND, json={})

    assert answered.status_code == 404


# When the mailer cannot send


async def test_a_code_the_mailer_cannot_send_is_told_on_the_form_while_it_cannot(
    clock: MockClock,
) -> None:
    mailer = RecordingAuthCodeMailer()
    mailer.refusing = True
    overrides = await _overrides(clock, mailer=mailer)

    async with serving(served_application(EMAIL_ENV), overrides) as served:
        _ = await log_in(served)
        first = await served.get(TWO_FACTOR_FORM_PATH)
        shown = _resend_of(await _code_form(served))
        again = _resend_of(await _code_form(served))

    assert first.status_code == 200
    assert (shown["send_failed"], again["send_failed"]) == (True, True)


async def test_the_first_display_of_the_form_tells_a_code_the_mailer_could_not_send(
    clock: MockClock,
) -> None:
    mailer = RecordingAuthCodeMailer()
    mailer.refusing = True
    overrides = await _overrides(clock, mailer=mailer)

    async with serving(served_application(EMAIL_ENV), overrides) as served:
        resend = _resend_of(await _pending(served))

    assert resend["send_failed"] is True


async def test_the_first_display_of_the_form_tells_the_wait_before_another_code(
    client: httpx.AsyncClient,
) -> None:
    resend = _resend_of(await _pending(client))

    assert (resend["available_in"], resend["send_failed"]) == (60, False)


async def test_a_failing_mailer_is_asked_once_however_often_the_form_is_shown(
    clock: MockClock,
) -> None:
    mailer = RecordingAuthCodeMailer()
    mailer.refusing = True
    overrides = await _overrides(clock, mailer=mailer)

    async with serving(served_application(EMAIL_ENV), overrides) as served:
        _ = await _pending(served)
        for _ in range(5):
            _ = await _code_form(served)
        attempts = mailer.attempts
        mailer.refusing = False
        clock.sleep(61)
        answered = await served.post(_RESEND, json={})

    assert attempts == 1
    assert answered.status_code == 202


async def test_a_client_speaking_json_is_told_the_code_could_not_be_sent(
    clock: MockClock,
) -> None:
    mailer = RecordingAuthCodeMailer()
    overrides = await _overrides(clock, mailer=mailer)

    async with serving(served_application(EMAIL_ENV), overrides) as served:
        _ = await log_in(served)
        _ = await served.get(TWO_FACTOR_FORM_PATH)
        mailer.refusing = True
        clock.sleep(61)
        answered = await served.post(_RESEND, json={})
        mailer.refusing = False
        finished = await submit_code(served, mailer.sent[0].code)

    assert answered.status_code == 503
    assert answered.json()["error"] == "send_failed"
    assert path_of(finished) == "/"


async def test_a_json_resend_the_mailer_cannot_send_is_told_on_the_form_reloaded(
    clock: MockClock,
) -> None:
    mailer = RecordingAuthCodeMailer()
    overrides = await _overrides(clock, mailer=mailer)

    async with serving(served_application(EMAIL_ENV), overrides) as served:
        before = _resend_of(await _pending(served))
        mailer.refusing = True
        clock.sleep(61)
        answered = await served.post(_RESEND, json={})
        reloaded = _resend_of(await _code_form(served))
        again = _resend_of(await _code_form(served))

    assert before["send_failed"] is False
    assert answered.status_code == 503
    assert (reloaded["send_failed"], again["send_failed"]) == (True, True)


@pytest.mark.parametrize("asked_by", ["json", "form"])
async def test_a_code_that_went_out_ends_the_failure_the_form_was_telling(
    clock: MockClock,
    asked_by: str,
) -> None:
    mailer = RecordingAuthCodeMailer()
    mailer.refusing = True
    app = served_application(EMAIL_CSRF_ENV, csrf=True)

    async with serving(app, await _overrides(clock, mailer=mailer)) as served:
        form = await _pending_with_tokens(served)
        mailer.refusing = False
        clock.sleep(61)
        answered = (
            await served.post(_RESEND, json={})
            if asked_by == "json"
            else await _resend_form(served, form)
        )
        shown = _resend_of(await _code_form(served))
        again = _resend_of(await _code_form(served))

    assert _resend_of(form)["send_failed"] is True
    assert answered.status_code == (202 if asked_by == "json" else 303)
    assert len(mailer.sent) == 1
    assert (shown["send_failed"], again["send_failed"]) == (False, False)

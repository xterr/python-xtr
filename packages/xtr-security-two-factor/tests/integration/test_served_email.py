"""Codes sent by email, served: signing in with the code the mailer was handed.

The fixture's application sends codes by email in its ``email`` environment,
through the mailer bundle and its ``null://`` transport, kept in this process.
Ada's address is confirmed before the application is served; every email the
mailer is handed is read back off the event it announces, as a deployment's
test reads it.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import Clock, MockClock
from xtr_mailer.event import MessageEvents
from xtr_mailer.testing import assert_email_count
from xtr_mime import Email

from tests.fixtures.two_factor_firewalls.config import (
    EMAIL_CODE_LIFETIME,
    EMAIL_ENV,
    EMAIL_SENDER,
)
from tests.fixtures.two_factor_firewalls.listeners import EMAILS
from tests.support.models import an_email_credential
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)
from xtr_security_two_factor import EmailCredentialRepositoryInterface
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Hashable

    import httpx

pytestmark = pytest.mark.anyio

#: Where ada's codes are sent.
_ADDRESS: Final = "ada@example.com"

#: What the code is read out of an email's text by.
_CODE: Final = re.compile(r"\b(\d{6})\b")


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant, for a test to move."""
    return MockClock()


@pytest.fixture
async def client(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the application sending codes by email, ada's address confirmed, on the clock."""
    EMAILS.clear()
    addresses = EmailCredentialRepository()
    await addresses.save(an_email_credential(recipient=_ADDRESS, confirmed_at=clock.now()))
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: Clock(clock),
        EmailCredentialRepositoryInterface: addresses,
    }
    async with serving(served_application(EMAIL_ENV), overrides) as served:
        yield served


def _emails() -> MessageEvents:
    """Return what the mailer announced, as its testing helpers read it."""
    events = MessageEvents()
    for event in EMAILS:
        events.add(event)
    return events


def _emailed_codes() -> list[str]:
    """Return the code each email sent so far carries, in order."""
    codes: list[str] = []
    for message in _emails().get_messages():
        found = _CODE.search(str(cast("Email", message).get_text_body()))
        assert found is not None
        codes.append(found.group(1))
    return codes


async def _asked_for_a_code(client: httpx.AsyncClient) -> str:
    """Sign ada in with her password, show the code form, and return the last code emailed."""
    _ = await log_in(client)
    form = await client.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    assert cast("dict[str, object]", form.json())["provider"] == "email"
    return _emailed_codes()[-1]


def _error_shown(form: httpx.Response) -> object:
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())["error"]


async def test_a_pending_sign_in_is_emailed_one_code_at_the_confirmed_address(
    client: httpx.AsyncClient,
) -> None:
    _ = await _asked_for_a_code(client)
    _ = await client.get(TWO_FACTOR_FORM_PATH)

    emails = _emails()
    assert_email_count(emails, 1, "null://")
    email = cast("Email", emails.get_messages()[0])
    assert [address.get_address() for address in email.get_to()] == [_ADDRESS]
    assert [address.get_address() for address in email.get_from()] == [EMAIL_SENDER]
    assert email.get_subject() == "Your verification code"
    assert "It expires in 2 minutes." in str(email.get_text_body())


async def test_the_emailed_code_finishes_the_sign_in(client: httpx.AsyncClient) -> None:
    code = await _asked_for_a_code(client)

    finished = await submit_code(client, code)
    home = await client.get("/")

    assert path_of(finished) == "/"
    assert home.json()["proofs"] == ["otp", "pwd"]


async def test_a_wrong_code_is_refused(client: httpx.AsyncClient) -> None:
    code = await _asked_for_a_code(client)

    refused = await submit_code(client, _wrong(code))

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "The verification code is not valid."
    )


async def test_five_wrong_tries_spend_the_code(client: httpx.AsyncClient) -> None:
    code = await _asked_for_a_code(client)
    for _ in range(5):
        _ = await submit_code(client, _wrong(code))

    refused = await submit_code(client, code)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "The verification code is not valid."
    )


async def test_a_code_that_ended_is_refused(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    code = await _asked_for_a_code(client)
    clock.sleep(EMAIL_CODE_LIFETIME + 1)

    refused = await submit_code(client, code)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH


async def test_a_code_that_finished_a_sign_in_is_refused_the_second_time(
    client: httpx.AsyncClient,
) -> None:
    code = await _asked_for_a_code(client)
    _ = await submit_code(client, code)
    _ = await client.get("/logout")

    _ = await log_in(client)
    _ = await client.get(TWO_FACTOR_FORM_PATH)
    refused = await submit_code(client, code)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert _error_shown(await client.get(TWO_FACTOR_FORM_PATH)) == (
        "The verification code is not valid."
    )


async def test_a_sign_in_asked_for_again_too_soon_is_emailed_nothing_and_the_live_code_works(
    client: httpx.AsyncClient,
) -> None:
    code = await _asked_for_a_code(client)
    _ = await client.get("/logout")

    _ = await log_in(client)
    form = await client.get(TWO_FACTOR_FORM_PATH)
    finished = await submit_code(client, code)

    assert form.status_code == 200
    assert_email_count(_emails(), 1, "null://")
    assert path_of(finished) == "/"


async def test_a_sign_in_past_the_send_limit_is_emailed_nothing_and_never_failed_for_it(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    for _ in range(5):
        _ = await _asked_for_a_code(client)
        _ = await client.get("/logout")
        clock.sleep(61)
    live = _emailed_codes()[-1]

    _ = await log_in(client)
    form = await client.get(TWO_FACTOR_FORM_PATH)
    finished = await submit_code(client, live)

    assert form.status_code == 200
    assert_email_count(_emails(), 5, "null://")
    assert path_of(finished) == "/"


def _wrong(code: str) -> str:
    """Return a code of the same length that is not ``code``: its last digit moved on."""
    return f"{code[:-1]}{(int(code[-1]) + 1) % 10}"

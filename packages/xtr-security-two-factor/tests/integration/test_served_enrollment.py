"""Managing second factors through the step's own enrolment routes, served.

The fixture's application serves the enrolment routes in its ``enrollment``
environment: an authenticator app, backup codes and codes by email offered,
browsers trusted on asking, both forms carrying a forgery token, and the
application's enrolment page rendered at :data:`ENROLLMENT_PAGE`. Ada signs in
with her password — no factor yet, so the sign-in finishes — and manages her
factors there, as a client speaking JSON and as a browser posting forms.
"""

from __future__ import annotations

import base64
import re
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_clock import Clock, MockClock
from xtr_mailer.event import MessageEvents
from xtr_mime import Email

from tests.fixtures.two_factor_firewalls.config import (
    ENROLLMENT_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
    ENROLLMENT_PAGE,
    ENROLLMENT_WHITELISTED_ENV,
    REAL_FACTORS_ENV,
)
from tests.fixtures.two_factor_firewalls.listeners import EMAILS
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
from tests.support.totp import code_at
from xtr_security_two_factor import EmailCredentialRepositoryInterface
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Hashable, Mapping

    import httpx

pytestmark = pytest.mark.anyio

_STATUS: Final = "/account/two-factor/status"
_TOTP: Final = "/account/two-factor/totp"
_TOTP_CONFIRM: Final = "/account/two-factor/totp/confirm"
_TOTP_REMOVE: Final = "/account/two-factor/totp/remove"
_BACKUP_CODES: Final = "/account/two-factor/backup-codes"
_EMAIL: Final = "/account/two-factor/email"
_EMAIL_CONFIRM: Final = "/account/two-factor/email/confirm"
_EMAIL_RESEND: Final = "/account/two-factor/email/resend"
_EMAIL_REMOVE: Final = "/account/two-factor/email/remove"

#: How long a sign-in stays recent: the trust resolver's default window.
_RECENT_WINDOW: Final = 2 * 3600

#: What the code is read out of an email's text by.
_CODE: Final = re.compile(r"\b(\d{6})\b")


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant, for a test to move."""
    return MockClock()


@pytest.fixture
async def client(clock: MockClock) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the application serving the enrolment routes, on the test's clock."""
    EMAILS.clear()
    app = served_application(ENROLLMENT_ENV, csrf=True)
    async with serving(app, {Clock: Clock(clock)}) as served:
        yield served


async def _signed_in(client: httpx.AsyncClient) -> httpx.Response:
    """Sign ada in with her password and the login form's token."""
    login_page = await client.get(LOGIN_PATH)
    return await log_in(client, csrf_token=cast("str", login_page.json()["csrf_token"]))


async def _finished_with(
    client: httpx.AsyncClient,
    code: str,
    *,
    trusted: bool = False,
) -> httpx.Response:
    """Sign ada in, then finish her step with ``code``, trusting the browser when told."""
    _ = await _signed_in(client)
    form = await client.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    return await submit_code(
        client,
        code,
        csrf_token=cast("str", form.json()["csrf_token"]),
        trusted=trusted,
    )


async def _page(client: httpx.AsyncClient) -> dict[str, object]:
    page = await client.get(ENROLLMENT_PAGE)
    assert page.status_code == 200, page.text
    return cast("dict[str, object]", page.json())


async def _posted(
    client: httpx.AsyncClient,
    path: str,
    fields: Mapping[str, str] | None = None,
) -> httpx.Response:
    """Post the page's form to ``path``, its forgery token with it."""
    token = cast("str", (await _page(client))["csrf_token"])
    return await client.post(path, data={**(fields or {}), "_csrf_token": token})


def _secret_of(shown: Mapping[str, object]) -> bytes:
    secret = cast("str", shown["secret"])
    return base64.b32decode(secret + "=" * (-len(secret) % 8))


async def _app_enrolled(client: httpx.AsyncClient, clock: MockClock) -> bytes:
    """Enrol an authenticator app for ada in JSON, and return its secret."""
    begun = await client.post(_TOTP, json={})
    assert begun.status_code == 201, begun.text
    secret = _secret_of(cast("dict[str, object]", begun.json()))
    confirmed = await client.post(_TOTP_CONFIRM, json={"code": code_at(clock.now(), secret)})
    assert confirmed.status_code == 200, confirmed.text
    return secret


def _emails() -> list[Email]:
    events = MessageEvents()
    for event in EMAILS:
        events.add(event)
    return [cast("Email", message) for message in events.get_messages()]


def _last_code_to(address: str) -> str:
    """Return the code the last email to ``address`` carries."""
    for email in reversed(_emails()):
        if [recipient.get_address() for recipient in email.get_to()] == [address]:
            found = _CODE.search(str(email.get_text_body()))
            if found is not None:
                return found.group(1)
    message = f"No code was emailed to {address}."
    raise AssertionError(message)


async def _address_enrolled(client: httpx.AsyncClient, clock: MockClock, address: str) -> None:
    """Enrol ``address`` for ada in JSON."""
    begun = await client.post(_EMAIL, json={"email": address})
    assert begun.status_code == 202, begun.text
    confirmed = await client.post(_EMAIL_CONFIRM, json={"code": _last_code_to(address)})
    assert confirmed.status_code == 200, confirmed.text
    clock.sleep(61)


# The status


async def test_the_status_tells_no_factor_before_any_is_enrolled(
    client: httpx.AsyncClient,
) -> None:
    _ = await _signed_in(client)

    status = await client.get(_STATUS)

    assert status.status_code == 200
    assert status.json() == {
        "totp": {"confirmed": False, "pending": False},
        "backup_codes": {"remaining": 0},
        "email": {"recipient": None, "pending": None},
    }


async def test_the_page_finds_every_route_by_its_endpoint(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)

    paths = cast("dict[str, object]", (await _page(client))["paths"])

    assert paths["two_factor_totp_begin"] == _TOTP
    assert paths["two_factor_email_remove"] == _EMAIL_REMOVE
    assert paths["two_factor_enrollment_status"] == _STATUS


async def test_the_applications_page_is_served_beside_the_steps_routes(
    client: httpx.AsyncClient,
) -> None:
    _ = await _signed_in(client)

    page = await client.get(ENROLLMENT_PAGE)
    status = await client.get(_STATUS)
    posted = await _posted(client, _BACKUP_CODES)
    shown = await _page(client)

    # The default page path is the application's, and the status answers beside it.
    assert ENROLLMENT_PAGE == "/account/two-factor"
    assert page.status_code == 200
    assert set(cast("dict[str, object]", page.json())) >= {"paths", "csrf_token", "status"}
    assert status.status_code == 200
    assert cast("dict[str, object]", status.json())["backup_codes"] == {"remaining": 0}
    assert path_of(posted) == ENROLLMENT_PAGE
    assert (shown["outcome"], len(cast("list[str]", shown["backup_codes"]))) == ("generated", 10)


# An authenticator app


async def test_an_app_is_begun_and_confirmed_in_json(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)

    begun = await client.post(_TOTP, json={})
    secret = _secret_of(cast("dict[str, object]", begun.json()))
    confirmed = await client.post(_TOTP_CONFIRM, json={"code": code_at(clock.now(), secret)})
    status = await client.get(_STATUS)

    assert begun.status_code == 201
    assert begun.headers["cache-control"] == "no-store"
    assert cast("str", begun.json()["provisioning_uri"]).startswith("otpauth://totp/")
    assert confirmed.json() == {"status": "confirmed"}
    assert status.json()["totp"] == {"confirmed": True, "pending": False}


async def test_an_app_begun_by_a_form_shows_its_secret_on_the_page_for_a_while(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)

    begun = await _posted(client, _TOTP)
    page = await client.get(ENROLLMENT_PAGE)
    clock.sleep(601)
    later = await _page(client)

    assert path_of(begun) == ENROLLMENT_PAGE
    assert page.json()["outcome"] == "begun"
    assert page.json()["totp_secret"]
    assert page.headers["cache-control"] == "no-store"
    assert later["totp_secret"] is None


async def test_a_sign_in_no_longer_recent_is_shown_no_secret(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await client.post(_TOTP, json={})
    clock.sleep(_RECENT_WINDOW + 1)

    page = await _page(client)

    assert page["recent"] is False
    assert page["totp_secret"] is None


async def test_a_confirmed_app_lets_backup_codes_follow_in_the_same_session(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await _app_enrolled(client, clock)

    home = await client.get("/")
    codes = await client.post(_BACKUP_CODES, json={})

    assert "otp" in cast("list[str]", home.json()["proofs"])
    assert codes.status_code == 201, codes.text


async def test_a_confirmed_app_never_keeps_the_sign_in_recent_longer(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    clock.sleep(_RECENT_WINDOW - 60)
    _ = await _app_enrolled(client, clock)
    clock.sleep(120)

    refused = await client.post(_BACKUP_CODES, json={})

    assert refused.status_code == 403
    assert refused.json()["error"] == "reauthentication_required"


async def test_a_wrong_code_confirms_nothing(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)
    _ = await client.post(_TOTP, json={})

    refused = await client.post(_TOTP_CONFIRM, json={"code": "000000"})

    assert refused.status_code == 422
    assert refused.json()["error"] == "invalid_code"


async def test_confirming_codes_count_under_the_accounts_limit(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)
    _ = await client.post(_TOTP, json={})
    for _ in range(20):
        _ = await client.post(_TOTP_CONFIRM, json={"code": "000000"})

    refused = await client.post(_TOTP_CONFIRM, json={"code": "000000"})

    assert refused.status_code == 429
    assert refused.json()["error"] == "too_many_attempts"
    assert cast("int", refused.json()["retry_after"]) > 0


async def test_an_app_is_removed_and_the_backup_codes_with_the_last_factor(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await _app_enrolled(client, clock)
    _ = await client.post(_BACKUP_CODES, json={})

    removed = await client.post(_TOTP_REMOVE, json={})
    status = await client.get(_STATUS)

    assert removed.json() == {"status": "removed"}
    assert status.json()["totp"] == {"confirmed": False, "pending": False}
    assert status.json()["backup_codes"] == {"remaining": 0}


async def test_removing_an_app_never_enrolled_is_refused(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)

    refused = await client.post(_TOTP_REMOVE, json={})

    assert refused.status_code == 409


# Backup codes


async def test_backup_codes_issued_to_a_form_are_shown_once(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await _app_enrolled(client, clock)

    issued = await _posted(client, _BACKUP_CODES)
    shown = await client.get(ENROLLMENT_PAGE)
    again = await _page(client)

    assert path_of(issued) == ENROLLMENT_PAGE
    assert len(cast("list[str]", shown.json()["backup_codes"])) == 10
    assert shown.headers["cache-control"] == "no-store"
    assert again["backup_codes"] == []


async def test_backup_codes_left_unread_too_long_are_dropped(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await _app_enrolled(client, clock)
    _ = await _posted(client, _BACKUP_CODES)
    clock.sleep(61)

    page = await _page(client)

    assert page["backup_codes"] == []


# An email address


async def test_an_address_is_begun_and_confirmed_with_the_code_sent_there(
    client: httpx.AsyncClient,
) -> None:
    _ = await _signed_in(client)

    begun = await client.post(_EMAIL, json={"email": "Jane@Example.COM"})
    confirmed = await client.post(
        _EMAIL_CONFIRM,
        json={"code": _last_code_to("Jane@example.com")},
    )
    status = await client.get(_STATUS)

    assert begun.status_code == 202
    assert confirmed.json() == {"status": "confirmed"}
    assert status.json()["email"] == {"recipient": "J***@e***.com", "pending": None}


async def test_an_address_that_is_none_is_refused(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)

    refused = await client.post(_EMAIL, json={"email": "not an address"})

    assert refused.status_code == 422
    assert refused.json()["error"] == "invalid_address"


@pytest.mark.parametrize("address", ['"ada"@example.com', "ada@[192.0.2.1]"])
async def test_a_quoted_mailbox_or_an_address_literal_is_refused(
    client: httpx.AsyncClient,
    address: str,
) -> None:
    _ = await _signed_in(client)

    refused = await client.post(_EMAIL, json={"email": address})

    assert refused.status_code == 422
    assert refused.json()["error"] == "invalid_address"
    assert _emails() == []


async def test_a_code_sent_to_one_address_never_confirms_another(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await client.post(_EMAIL, json={"email": "first@example.com"})
    first_code = _last_code_to("first@example.com")
    clock.sleep(61)
    _ = await client.post(_EMAIL, json={"email": "second@example.com"})

    refused = await client.post(_EMAIL_CONFIRM, json={"code": first_code})
    confirmed = await client.post(
        _EMAIL_CONFIRM,
        json={"code": _last_code_to("second@example.com")},
    )

    assert refused.status_code == 422
    assert confirmed.status_code == 200


async def test_the_enrolment_code_is_sent_again(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await client.post(_EMAIL, json={"email": "jane@example.com"})
    too_soon = await client.post(_EMAIL_RESEND, json={})
    clock.sleep(61)

    sent = await client.post(_EMAIL_RESEND, json={})

    assert too_soon.status_code == 429
    assert sent.status_code == 202
    assert len(_emails()) == 2


async def test_confirming_with_nothing_begun_is_refused(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)

    refused = await client.post(_EMAIL_CONFIRM, json={"code": "123456"})

    assert refused.status_code == 409
    assert refused.json()["error"] == "nothing_begun"


async def test_the_address_replaced_is_told_of_the_change(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    await _address_enrolled(client, clock, "old@example.com")

    _ = await client.post(_EMAIL, json={"email": "new@example.com"})
    _ = await client.post(_EMAIL_CONFIRM, json={"code": _last_code_to("new@example.com")})

    notices = [
        email
        for email in _emails()
        if email.get_subject() == "A change to your sign-in"
        and [recipient.get_address() for recipient in email.get_to()] == ["old@example.com"]
    ]
    assert len(notices) == 2


async def test_each_change_of_the_factors_is_told_once(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    await _address_enrolled(client, clock, "jane@example.com")
    _ = await _app_enrolled(client, clock)

    removed = await client.post(_TOTP_REMOVE, json={})

    notices = [email for email in _emails() if email.get_subject() == "A change to your sign-in"]
    assert removed.status_code == 200, removed.text
    assert len(notices) == 3


async def test_an_address_is_removed(client: httpx.AsyncClient, clock: MockClock) -> None:
    _ = await _signed_in(client)
    await _address_enrolled(client, clock, "jane@example.com")

    removed = await _posted(client, _EMAIL_REMOVE)
    page = await _page(client)

    assert path_of(removed) == ENROLLMENT_PAGE
    assert page["outcome"] == "removed"
    assert cast("dict[str, object]", page["status"])["email"] == {
        "recipient": None,
        "pending": None,
    }


# Who may change the factors


async def test_a_form_carrying_no_token_is_refused(client: httpx.AsyncClient) -> None:
    _ = await _signed_in(client)

    refused = await client.post(_TOTP, data={})

    assert refused.status_code == 403


async def test_a_sign_in_no_longer_recent_is_asked_to_sign_in_again_in_json(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    clock.sleep(_RECENT_WINDOW + 1)

    refused = await client.post(_TOTP, json={})

    assert refused.status_code == 403
    assert refused.json()["error"] == "reauthentication_required"


async def test_a_form_no_longer_recent_signs_in_again_and_comes_back_to_the_page(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    secret = await _app_enrolled(client, clock)
    clock.sleep(_RECENT_WINDOW + 1)

    asked = await _posted(client, _BACKUP_CODES)
    clock.sleep(30)
    login = await _signed_in(client)
    followed = await client.get(path_of(login))
    form = await client.get(TWO_FACTOR_FORM_PATH)
    finished = await submit_code(
        client,
        code_at(clock.now(), secret),
        csrf_token=cast("str", form.json()["csrf_token"]),
    )

    assert path_of(asked) == LOGIN_PATH
    assert path_of(login) == ENROLLMENT_PAGE
    assert path_of(followed) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == ENROLLMENT_PAGE


async def test_a_pending_sign_in_is_sent_to_its_code_form(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    _ = await _app_enrolled(client, clock)
    _ = await client.get("/logout")
    _ = await _signed_in(client)

    sent = await client.post(_TOTP_REMOVE, json={})

    assert path_of(sent) == TWO_FACTOR_FORM_PATH


async def test_a_remembered_sign_in_cannot_change_the_factors(
    client: httpx.AsyncClient,
) -> None:
    login_page = await client.get(LOGIN_PATH)
    _ = await log_in(
        client,
        remember=True,
        csrf_token=cast("str", login_page.json()["csrf_token"]),
    )
    client.cookies.delete("xtr_session")

    refused = await client.post(_TOTP, json={})

    assert refused.status_code not in {200, 201}
    assert path_of(refused) == LOGIN_PATH


async def test_a_browser_trusted_to_skip_the_step_cannot_change_the_factors(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    secret = await _app_enrolled(client, clock)
    _ = await client.get("/logout")
    clock.sleep(30)
    _ = await _finished_with(client, code_at(clock.now(), secret), trusted=True)
    _ = await client.get("/logout")
    _ = await _signed_in(client)

    refusals = [
        await client.post(_TOTP_REMOVE, json={}),
        await client.post(_TOTP, json={}),
        await client.post(_EMAIL, json={"email": "thief@example.com"}),
        await client.post(_BACKUP_CODES, json={}),
    ]

    assert [refused.json()["error"] for refused in refusals] == [
        "reauthentication_required",
    ] * 4
    assert (await client.get(_STATUS)).json()["totp"]["confirmed"] is True


async def _on_a_trusted_browser(client: httpx.AsyncClient, clock: MockClock) -> bytes:
    """Enrol ada's app, trust the browser, and sign her in on it again; return the app's secret."""
    _ = await _signed_in(client)
    secret = await _app_enrolled(client, clock)
    _ = await client.get("/logout")
    clock.sleep(30)
    _ = await _finished_with(client, code_at(clock.now(), secret), trusted=True)
    _ = await client.get("/logout")
    assert path_of(await _signed_in(client)) == "/"
    return secret


async def test_a_client_told_to_sign_in_again_proves_its_second_factor_on_a_trusted_browser(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _on_a_trusted_browser(client, clock)

    refused = await client.post(_TOTP, json={})
    clock.sleep(30)
    _ = await _signed_in(client)
    home = await client.get("/")

    assert refused.json()["error"] == "reauthentication_required"
    assert path_of(home) == TWO_FACTOR_FORM_PATH


async def test_a_form_on_a_trusted_browser_proves_its_second_factor_again_then_acts(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    secret = await _on_a_trusted_browser(client, clock)

    asked = await _posted(client, _BACKUP_CODES)
    clock.sleep(30)
    login = await _signed_in(client)
    followed = await client.get(path_of(login))
    form = await client.get(TWO_FACTOR_FORM_PATH)
    finished = await submit_code(
        client,
        code_at(clock.now(), secret),
        csrf_token=cast("str", form.json()["csrf_token"]),
    )
    acted = await _posted(client, _BACKUP_CODES)
    page = await _page(client)

    assert path_of(asked) == LOGIN_PATH
    assert path_of(followed) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == ENROLLMENT_PAGE
    assert path_of(acted) == ENROLLMENT_PAGE
    assert page["outcome"] == "generated"


async def test_an_app_enrolled_again_retires_the_trusted_browsers(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await _signed_in(client)
    first = await _app_enrolled(client, clock)
    _ = await client.get("/logout")
    clock.sleep(30)
    _ = await _finished_with(client, code_at(clock.now(), first), trusted=True)
    clock.sleep(30)
    _ = await _app_enrolled(client, clock)
    _ = await client.get("/logout")

    login = await _signed_in(client)
    home = await client.get("/")

    assert path_of(login) == "/"
    assert path_of(home) == TWO_FACTOR_FORM_PATH


async def test_with_the_routes_off_they_answer_not_found() -> None:
    async with serving(served_application(REAL_FACTORS_ENV)) as client:
        _ = await log_in(client)

        answered = await client.post(_TOTP, json={})

    assert answered.status_code == 404


async def test_a_sign_in_that_skipped_its_step_is_told_it_needs_a_second_factor(
    clock: MockClock,
) -> None:
    addresses = EmailCredentialRepository()
    await addresses.save(an_email_credential(confirmed_at=clock.now()))
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: Clock(clock),
        EmailCredentialRepositoryInterface: addresses,
    }
    app = served_application(ENROLLMENT_WHITELISTED_ENV, csrf=True)

    async with serving(app, overrides) as client:
        login = await _signed_in(client)
        refused = await client.post(_TOTP, json={})
        posted = await _posted(client, _TOTP)
        page = await _page(client)

    assert path_of(login) == "/"
    assert refused.status_code == 403
    assert refused.json()["error"] == "second_factor_required"
    assert path_of(posted) == ENROLLMENT_PAGE
    assert (page["error"], page["second_factor_required"]) == ("second_factor_required", True)


async def _with_an_address_confirmed(
    clock: MockClock,
) -> dict[type | tuple[type, Hashable], object]:
    """Return the overrides serving ada with an address confirmed, on the test's clock."""
    addresses = EmailCredentialRepository()
    await addresses.save(an_email_credential(confirmed_at=clock.now()))
    return {Clock: Clock(clock), EmailCredentialRepositoryInterface: addresses}


async def test_a_first_factor_proving_several_manages_a_factor_held(clock: MockClock) -> None:
    app = served_application(ENROLLMENT_MULTI_FACTOR_ENV, csrf=True)

    async with serving(app, await _with_an_address_confirmed(clock)) as client:
        login = await _signed_in(client)
        begun = await client.post(_TOTP, json={})

    assert path_of(login) == "/"
    assert begun.status_code == 201, begun.text


async def test_a_key_held_without_its_holder_checked_manages_no_factor_held(
    clock: MockClock,
) -> None:
    app = served_application(ENROLLMENT_KEY_HELD_ENV, csrf=True)

    async with serving(app, await _with_an_address_confirmed(clock)) as client:
        login = await _signed_in(client)
        refused = await client.post(_TOTP, json={})

    assert path_of(login) == "/"
    assert refused.status_code == 403
    assert refused.json()["error"] == "second_factor_required"


async def test_an_applications_own_guard_governs_the_steps_routes(clock: MockClock) -> None:
    app = served_application(ENROLLMENT_OWN_GUARD_ENV, csrf=True)

    async with serving(app, {Clock: Clock(clock)}) as client:
        login = await _signed_in(client)
        refused = await client.post(_TOTP, json={})

    assert path_of(login) == "/"
    assert refused.status_code == 403
    assert refused.json()["error"] == "second_factor_required"

"""The second step, served: a browser signing in with a password, then a code.

The fixture's ``main`` firewall signs users in with a form, remembers them when
they ask, and asks ``ada`` — enrolled in the ``totp`` provider — for a code once
her password is proven; ``eve`` enrolled in nothing. Each test drives a browser
through the served application and asserts on what it is answered.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import httpx
import pytest
from xtr_clock import Clock, MockClock
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_core.user.in_memory_user_provider import InMemoryUserProvider

from tests.fixtures.two_factor_firewalls.config import (
    CODE_LIMIT,
    PASSWORD,
    PENDING_LIFETIME,
    SCOPED_REQUIRED_HANDLER_ENV,
    USERS,
)
from tests.fixtures.two_factor_firewalls.listeners import FINISHED_USER_CLASSES
from tests.fixtures.two_factor_firewalls.services import ANSWERED_BY
from tests.support.providers import CODE, FakeProvider
from tests.support.served import (
    LOGIN_PATH,
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Hashable

pytestmark = pytest.mark.anyio

#: The cookie the session's ID travels in.
_SESSION_COOKIE: Final = "xtr_session"

#: The cookie a remembered sign-in travels in.
_REMEMBER_ME_COOKIE: Final = "REMEMBERME"

#: A code the provider does not accept.
_WRONG_CODE: Final = "000000"


@pytest.fixture
def clock() -> MockClock:
    """Freeze the application's clock at the current instant, for a test to move."""
    return MockClock()


@pytest.fixture
def totp() -> FakeProvider:
    """The provider ``ada`` enrolled in, for a test to read back."""
    return FakeProvider()


@pytest.fixture
def users() -> InMemoryUserProvider:
    """The users the firewall loads, for a test to change between two requests."""
    return InMemoryUserProvider(USERS)


@pytest.fixture
async def client(
    clock: MockClock,
    totp: FakeProvider,
    users: InMemoryUserProvider,
) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application with the test's clock, provider and users."""
    FINISHED_USER_CLASSES.clear()
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: Clock(clock),
        (FakeProvider, "totp"): totp,
        (InMemoryUserProvider, "users"): users,
    }
    async with serving(served_application(), overrides) as served:
        yield served


def _cookie_set_by(response: httpx.Response, name: str) -> str | None:
    """Return the value ``response`` sets the cookie ``name`` to, or ``None`` when it sets none."""
    for header in response.headers.get_list("set-cookie"):
        cookie, _, _ = header.partition(";")
        cookie_name, _, value = cookie.partition("=")
        if cookie_name.strip() == name and value not in {"", "deleted"}:
            return value
    return None


async def _shown_form(client: httpx.AsyncClient) -> dict[str, object]:
    form = await client.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())


async def test_a_password_alone_leaves_the_sign_in_pending_on_the_code_form(
    client: httpx.AsyncClient,
) -> None:
    login = await log_in(client)

    assert login.status_code == 302
    assert (await _shown_form(client))["provider"] == "totp"


async def test_the_right_code_finishes_the_sign_in_with_both_proofs(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    finished = await submit_code(client)
    home = await client.get("/")

    assert path_of(finished) == "/"
    assert home.status_code == 200
    assert home.json() == {
        "user": "ada",
        "user_class": "InMemoryUser",
        "token": "UsernamePasswordToken",
        "proofs": ["otp", "pwd"],
    }


async def test_a_user_with_no_second_factor_is_signed_in_by_the_password_alone(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client, "eve")

    home = await client.get("/")

    assert home.status_code == 200
    assert home.json()["proofs"] == ["pwd"]


async def test_the_session_id_changes_as_the_sign_in_finishes(client: httpx.AsyncClient) -> None:
    _ = await log_in(client)
    pending = client.cookies.get(_SESSION_COOKIE)

    _ = await submit_code(client)

    assert pending is not None
    assert client.cookies.get(_SESSION_COOKIE) not in {None, pending}


async def test_a_sign_in_asking_to_be_remembered_is_given_the_cookie_once_it_finishes(
    client: httpx.AsyncClient,
) -> None:
    login = await log_in(client, remember=True)
    finished = await submit_code(client)

    assert _cookie_set_by(login, _REMEMBER_ME_COOKIE) is None
    assert _cookie_set_by(finished, _REMEMBER_ME_COOKIE) is not None


async def test_a_pending_sign_in_lasts_across_requests(client: httpx.AsyncClient) -> None:
    _ = await log_in(client)

    for _visit in range(2):
        assert (await _shown_form(client))["provider"] == "totp"
        assert (await client.get("/public")).json() == {"user": "ada"}
    finished = await submit_code(client)

    assert path_of(finished) == "/"


async def test_the_finished_sign_in_carries_the_user_the_provider_loaded(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)
    _ = await client.get(TWO_FACTOR_FORM_PATH)

    _ = await submit_code(client)
    finished = list(FINISHED_USER_CLASSES)

    assert finished == [InMemoryUser]


async def test_a_user_whose_password_changed_while_pending_is_signed_out(
    client: httpx.AsyncClient,
    users: InMemoryUserProvider,
) -> None:
    _ = await log_in(client)
    users.add_user(InMemoryUser("ada", "another-password", roles=["ROLE_USER"]))

    sent = await client.get(TWO_FACTOR_FORM_PATH)

    assert path_of(sent) == LOGIN_PATH


async def test_a_user_whose_role_was_withdrawn_while_pending_is_signed_out(
    client: httpx.AsyncClient,
    users: InMemoryUserProvider,
) -> None:
    _ = await log_in(client)
    users.add_user(InMemoryUser("ada", PASSWORD, roles=[]))

    sent = await client.get(TWO_FACTOR_FORM_PATH)

    assert path_of(sent) == LOGIN_PATH


async def test_an_account_disabled_while_pending_cannot_finish_the_sign_in(
    client: httpx.AsyncClient,
    users: InMemoryUserProvider,
) -> None:
    _ = await log_in(client)
    users.add_user(InMemoryUser("ada", PASSWORD, roles=["ROLE_USER"], enabled=False))

    _ = await submit_code(client)
    home = await client.get("/")

    assert path_of(home) == LOGIN_PATH


async def test_a_wrong_code_returns_to_the_form_naming_the_error_once(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    refused = await submit_code(client, _WRONG_CODE)
    shown = await _shown_form(client)
    again = await _shown_form(client)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert shown["error"] == InvalidTwoFactorCodeError.MESSAGE_KEY
    assert again["error"] is None


async def test_a_wrong_code_leaves_the_sign_in_pending(client: httpx.AsyncClient) -> None:
    _ = await log_in(client)
    _ = await submit_code(client, _WRONG_CODE)

    finished = await submit_code(client)

    assert path_of(finished) == "/"


async def test_codes_beyond_the_limit_are_refused_before_anything_checks_them(
    client: httpx.AsyncClient,
    totp: FakeProvider,
) -> None:
    _ = await log_in(client)
    for _attempt in range(CODE_LIMIT):
        _ = await submit_code(client, _WRONG_CODE)

    throttled = await submit_code(client)
    shown = await _shown_form(client)

    assert path_of(throttled) == TWO_FACTOR_FORM_PATH
    assert "Too many failed login attempts" in str(shown["error"])
    assert totp.checked == [("ada", _WRONG_CODE)] * CODE_LIMIT


async def test_codes_beyond_the_limit_are_refused_right_after_the_password_again(
    client: httpx.AsyncClient,
    totp: FakeProvider,
) -> None:
    _ = await log_in(client)
    for _attempt in range(CODE_LIMIT):
        _ = await submit_code(client, _WRONG_CODE)

    _ = await log_in(client)
    refused = await submit_code(client)
    home = await client.get("/")

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert path_of(home) == TWO_FACTOR_FORM_PATH
    assert ("ada", CODE) not in totp.checked


async def test_a_remembered_login_buys_no_fresh_guesses(
    clock: MockClock,
    totp: FakeProvider,
    users: InMemoryUserProvider,
) -> None:
    # A login a remember-me cookie made proved no code: it must not forget
    # the codes guessed meanwhile, in another browser, for the same account.
    app = served_application()
    overrides: dict[type | tuple[type, Hashable], object] = {
        Clock: Clock(clock),
        (FakeProvider, "totp"): totp,
        (InMemoryUserProvider, "users"): users,
    }
    async with serving(app, overrides) as remembered:
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="https://testserver",
        ) as guessing:
            _ = await log_in(remembered, remember=True)
            _ = await submit_code(remembered)
            _ = await log_in(guessing)
            for _attempt in range(CODE_LIMIT):
                _ = await submit_code(guessing, _WRONG_CODE)
            remembered.cookies.delete(_SESSION_COOKIE)
            home = await remembered.get("/signed-in")

            refused = await submit_code(guessing)

    assert home.status_code == 200, home.text
    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert totp.checked.count(("ada", CODE)) == 1


async def test_another_page_sends_the_pending_sign_in_to_the_form_and_back_after(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    sent = await client.get("/account")
    finished = await submit_code(client)

    assert path_of(sent) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/account"


async def test_a_page_refusing_the_pending_sign_in_itself_sends_it_to_the_form(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    sent = await client.get("/public/admin")

    assert path_of(sent) == TWO_FACTOR_FORM_PATH


async def test_a_public_page_is_handed_the_pending_sign_ins_user(
    client: httpx.AsyncClient,
) -> None:
    # Pinned: a pending sign-in is authenticated, so CurrentUser() returns its
    # user wherever the firewall lets it through.
    _ = await log_in(client)

    page = await client.get("/public")

    assert page.status_code == 200
    assert page.json() == {"user": "ada"}


async def test_a_page_asking_only_for_someone_signed_in_waits_for_the_second_factor(
    client: httpx.AsyncClient,
) -> None:
    # A pending sign-in satisfies IS_AUTHENTICATED, yet the second step holds
    # it to the paths open to anyone or to the step itself.
    _ = await log_in(client)

    sent = await client.get("/signed-in")
    finished = await submit_code(client)
    page = await client.get("/signed-in")

    assert path_of(sent) == TWO_FACTOR_FORM_PATH
    assert path_of(finished) == "/signed-in"
    assert page.status_code == 200
    assert page.json() == {"user": "ada"}


async def test_the_code_form_names_the_way_out(client: httpx.AsyncClient) -> None:
    _ = await log_in(client)

    assert (await _shown_form(client))["logout"] == "/logout"


async def test_logging_out_mid_step_abandons_the_pending_sign_in(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client)

    logged_out = await client.get("/logout")
    form = await client.get(TWO_FACTOR_FORM_PATH)

    assert path_of(logged_out) == "/"
    assert path_of(form) == LOGIN_PATH


async def test_a_pending_sign_in_kept_too_long_is_sent_back_to_the_login_page(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await log_in(client)
    clock.sleep(PENDING_LIFETIME + 1)

    sent = await client.get(TWO_FACTOR_FORM_PATH)
    again = await client.get(TWO_FACTOR_FORM_PATH)
    signed_in_again = await log_in(client)

    assert path_of(sent) == LOGIN_PATH
    assert path_of(again) == LOGIN_PATH
    # The page the expired sign-in asked for is kept: the password proven
    # again returns there, to a fresh pending sign-in's code form.
    assert path_of(signed_in_again) == TWO_FACTOR_FORM_PATH


async def test_a_code_for_a_pending_sign_in_kept_too_long_is_refused(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await log_in(client)
    clock.sleep(PENDING_LIFETIME + 1)

    refused = await submit_code(client)
    home = await client.get("/")

    assert refused.status_code == 302
    assert path_of(home) == LOGIN_PATH


async def test_a_pending_sign_in_within_its_lifetime_finishes(
    client: httpx.AsyncClient,
    clock: MockClock,
) -> None:
    _ = await log_in(client)
    clock.sleep(PENDING_LIFETIME - 1)

    finished = await submit_code(client)

    assert path_of(finished) == "/"


async def test_a_firewall_without_the_step_signs_in_with_the_password_alone(
    client: httpx.AsyncClient,
) -> None:
    _ = await log_in(client, check_path="/other/login_check")

    home = await client.get("/other/home")

    assert home.status_code == 200
    assert home.json()["user"] == "ada"
    assert home.json()["proofs"] == ["pwd"]


async def test_a_required_handler_of_each_request_answers_a_refusing_page() -> None:
    ANSWERED_BY.clear()
    async with serving(served_application(SCOPED_REQUIRED_HANDLER_ENV)) as scoped:
        _ = await log_in(scoped)

        first = await scoped.get("/public/admin")
        second = await scoped.get("/public/admin")

    assert [path_of(first), path_of(second)] == [TWO_FACTOR_FORM_PATH, TWO_FACTOR_FORM_PATH]
    assert len(ANSWERED_BY) == 2
    assert ANSWERED_BY[0] is not ANSWERED_BY[1]

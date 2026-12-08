"""The README's quick start, served: it builds, enrols a user, and asks her for a code.

The application is the quick start as the README writes it — the firewall, the
factors, the stores and the pages — with the three secrets it reads set in its
environment. Ada signs in with her password alone until she enrols an app;
from then on a new browser is asked for the app's code, or one of her backup
codes, and the browser she trusts signs in with her password alone.
"""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING, Final, cast, final

import httpx
import pytest
from fastapi import FastAPI
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup

from tests.fixtures.quick_start.pages import route_the_pages
from tests.fixtures.quick_start.users import PASSWORD
from tests.support.encryption import KEY
from tests.support.served import TWO_FACTOR_FORM_PATH, path_of, serving
from tests.support.totp import code_at
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

pytestmark = pytest.mark.anyio

#: The secrets the quick start reads from its environment.
_ENVIRON: Final = {
    "TWO_FACTOR_ENCRYPTION_KEY": KEY,
    "TWO_FACTOR_TRUSTED_DEVICE_SECRET": "quick-start-trusted-device-secret",
    "TWO_FACTOR_THROTTLING_SECRET": "quick-start-throttling-secret-of-32-bytes",
}

#: The length of one time step of the app's codes.
_PERIOD: Final = 30

#: The status a refused logout is answered with.
_FORBIDDEN: Final = 403


@final
class _Served:
    """The quick start, its clock, and the app ada enrolled."""

    def __init__(self, app: FastAPI, clock: MockClock) -> None:
        self.app = app
        self.clock = clock
        self.secret = b""

    def browser(self) -> httpx.AsyncClient:
        """Return a browser of its own, holding no cookie yet."""
        transport = httpx.ASGITransport(self.app, raise_app_exceptions=False)
        return httpx.AsyncClient(transport=transport, base_url="https://testserver")

    def code(self) -> str:
        """Return the app's code of a time step no sign-in has used yet."""
        self.clock.sleep(_PERIOD)
        return code_at(self.clock.now(), self.secret)


@pytest.fixture
async def served() -> AsyncGenerator[_Served]:
    """Serve the quick start on a clock the test moves."""
    clock = MockClock()
    app = FastAPI()
    route_the_pages(app)
    setup(
        app,
        Kernel(
            "tests.fixtures.quick_start",
            env="test",
            bundles={TwoFactorBundle: {"all": True}},
            environ=_ENVIRON,
        ),
    )
    async with serving(app, {Clock: Clock(clock)}):
        yield _Served(app, clock)


async def _log_in(browser: httpx.AsyncClient) -> httpx.Response:
    """Submit the login form as ada, with the forgery token the login page minted."""
    page = cast("dict[str, str]", (await browser.get("/login")).json())
    return await browser.post(
        "/login_check",
        data={"_username": "ada", "_password": PASSWORD, "_csrf_token": page["csrf_token"]},
    )


async def _submit(
    browser: httpx.AsyncClient,
    code: str,
    *,
    trusted: bool = False,
) -> httpx.Response:
    """Submit the code form the way the page describes it."""
    form = cast("dict[str, str | None]", (await browser.get(TWO_FACTOR_FORM_PATH)).json())
    fields = {
        cast("str", form["code_field"]): code,
        cast("str", form["csrf_field"]): cast("str", form["csrf_token"]),
    }
    if trusted:
        fields[cast("str", form["trusted_field"])] = "1"
    return await browser.post(cast("str", form["action"]), data=fields)


async def _enrolled(served: _Served) -> list[str]:
    """Sign ada in, enrol her app and issue her backup codes; return the codes."""
    async with served.browser() as browser:
        _ = await _log_in(browser)
        begun = cast("dict[str, str]", (await browser.post("/account/totp")).json())
        served.secret = base64.b32decode(begun["secret"] + "=" * (-len(begun["secret"]) % 8))
        confirmed = await browser.post("/account/totp/confirm", json={"code": served.code()})
        assert confirmed.json() == {"confirmed": True}
        issued = await browser.post("/account/backup-codes")
    return cast("dict[str, list[str]]", issued.json())["codes"]


async def test_a_user_with_no_factor_signs_in_with_the_password(served: _Served) -> None:
    async with served.browser() as browser:
        logged_in = await _log_in(browser)
        home = await browser.get("/")

    assert path_of(logged_in) == "/"
    assert home.json()["user"] == "ada"


async def test_an_enrolled_user_is_asked_for_the_apps_code(served: _Served) -> None:
    _ = await _enrolled(served)

    async with served.browser() as browser:
        _ = await _log_in(browser)
        held = await browser.get("/")
        form = cast("dict[str, object]", (await browser.get(TWO_FACTOR_FORM_PATH)).json())
        finished = await _submit(browser, served.code())
        home = await browser.get("/")

    assert path_of(held) == TWO_FACTOR_FORM_PATH
    assert form["provider"] == "totp"
    assert path_of(finished) == "/"
    assert home.json()["user"] == "ada"


async def test_a_backup_code_finishes_the_step(served: _Served) -> None:
    codes = await _enrolled(served)

    async with served.browser() as browser:
        _ = await _log_in(browser)
        finished = await _submit(browser, codes[0])
        home = await browser.get("/")

    assert path_of(finished) == "/"
    assert home.json()["user"] == "ada"


async def test_a_trusted_browser_signs_in_with_the_password_alone(served: _Served) -> None:
    _ = await _enrolled(served)

    async with served.browser() as browser:
        _ = await _log_in(browser)
        _ = await _submit(browser, served.code(), trusted=True)
        browser.cookies.delete("xtr_session")
        logged_in = await _log_in(browser)
        home = await browser.get("/")

    assert path_of(logged_in) == "/"
    assert home.json()["user"] == "ada"


async def test_the_logout_the_home_page_renders_carries_its_forgery_token(
    served: _Served,
) -> None:
    async with served.browser() as browser:
        _ = await _log_in(browser)
        logout = cast("dict[str, object]", (await browser.get("/")).json()["logout"])

    assert logout["action"] == "/logout"
    assert logout["csrf_field"] == "_csrf_token"
    assert cast("dict[str, str]", logout["fields"])["_csrf_token"] != ""


async def test_the_logout_the_home_page_renders_signs_the_user_out(served: _Served) -> None:
    async with served.browser() as browser:
        _ = await _log_in(browser)
        logout = cast("dict[str, object]", (await browser.get("/")).json()["logout"])
        logged_out = await browser.post(
            cast("str", logout["action"]),
            data=cast("dict[str, str]", logout["fields"]),
        )
        home = await browser.get("/")

    assert path_of(logged_out) == "/"
    assert path_of(home) == "/login"


async def test_a_logout_carrying_no_forgery_token_is_refused(served: _Served) -> None:
    async with served.browser() as browser:
        _ = await _log_in(browser)
        refused = await browser.post("/logout")
        home = await browser.get("/")

    assert refused.status_code == _FORBIDDEN
    assert home.json()["user"] == "ada"

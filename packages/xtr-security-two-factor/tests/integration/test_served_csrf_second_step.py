"""The code form carrying a forgery token, served beside a login form carrying one.

The security bundle checks the forgery token a passport carries on a firewall
whose form login carries one; the second step's code form puts its own token on
its passport, under its own id, and the same check settles it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from tests.fixtures.two_factor_firewalls.config import CSRF_ENV
from tests.support.served import (
    LOGIN_PATH,
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application with both forms carrying a forgery token."""
    async with serving(served_application(CSRF_ENV, csrf=True)) as served:
        yield served


async def _pending(client: httpx.AsyncClient) -> dict[str, object]:
    """Sign in with the password and the login form's token; return the code form."""
    login_page = await client.get(LOGIN_PATH)
    token = cast("str", login_page.json()["csrf_token"])
    login = await log_in(client, csrf_token=token)
    assert path_of(login) == "/"
    form = await client.get(TWO_FACTOR_FORM_PATH)
    assert form.status_code == 200, form.text
    return cast("dict[str, object]", form.json())


async def test_the_code_form_names_the_token_it_carries(client: httpx.AsyncClient) -> None:
    form = await _pending(client)

    assert form["csrf_token_id"] == "two_factor"
    assert form["csrf_token"]


async def test_a_code_with_the_forms_token_finishes_the_sign_in(
    client: httpx.AsyncClient,
) -> None:
    form = await _pending(client)

    finished = await submit_code(client, csrf_token=cast("str", form["csrf_token"]))

    assert path_of(finished) == "/"
    assert (await client.get("/")).status_code == 200


@pytest.mark.parametrize("presented", [None, "forged"], ids=["no-token", "forged-token"])
async def test_a_code_without_the_forms_token_is_refused(
    client: httpx.AsyncClient,
    presented: str | None,
) -> None:
    _ = await _pending(client)

    refused = await submit_code(client, csrf_token=presented)
    form = await client.get(TWO_FACTOR_FORM_PATH)

    assert path_of(refused) == TWO_FACTOR_FORM_PATH
    assert form.json()["error"] == "Invalid CSRF token."
    assert path_of(await client.get("/")) == TWO_FACTOR_FORM_PATH

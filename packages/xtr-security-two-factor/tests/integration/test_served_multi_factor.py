"""A user who enrolled two second factors, served: one of them, or every one.

``ada`` is enrolled in ``totp`` and, here, in ``sms`` too. By default one
proven factor finishes the sign-in; with ``multi_factor`` she is asked for
each in turn, the one registered first first.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from tests.fixtures.two_factor_firewalls.bundle import SMS_CODE
from tests.fixtures.two_factor_firewalls.config import MULTI_FACTOR_ENV
from tests.support.providers import FakeProvider
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    path_of,
    served_application,
    serving,
    submit_code,
)

if TYPE_CHECKING:
    from contextlib import AbstractAsyncContextManager

    import httpx

pytestmark = pytest.mark.anyio


def _served(env: str = "test") -> AbstractAsyncContextManager[httpx.AsyncClient]:
    """Serve the fixture's application, built in ``env``, with ``ada`` enrolled in both."""
    sms = FakeProvider(SMS_CODE, method=AuthenticationMethod.SMS)
    return serving(served_application(env), {(FakeProvider, "sms"): sms})


async def _form(client: httpx.AsyncClient) -> dict[str, object]:
    shown = await client.get(TWO_FACTOR_FORM_PATH)
    assert shown.status_code == 200, shown.text
    return cast("dict[str, object]", shown.json())


async def test_one_proven_factor_finishes_the_sign_in_by_default() -> None:
    async with _served() as client:
        _ = await log_in(client)
        form = await _form(client)
        finished = await submit_code(client)
        home = await client.get("/")

    assert (form["provider"], form["others"]) == ("totp", ["sms"])
    assert path_of(finished) == "/"
    assert home.json()["proofs"] == ["otp", "pwd"]


async def test_every_factor_is_asked_for_in_turn_when_told_to() -> None:
    async with _served(MULTI_FACTOR_ENV) as client:
        _ = await log_in(client)
        first = await _form(client)
        owed = await submit_code(client)
        second = await _form(client)
        finished = await submit_code(client, SMS_CODE)
        home = await client.get("/")

    assert (first["provider"], first["others"]) == ("totp", ["sms"])
    assert path_of(owed) == TWO_FACTOR_FORM_PATH
    assert (second["provider"], second["others"]) == ("sms", [])
    assert path_of(finished) == "/"
    assert home.json()["proofs"] == ["otp", "pwd", "sms"]


async def test_a_sign_in_owing_another_factor_is_not_finished() -> None:
    async with _served(MULTI_FACTOR_ENV) as client:
        _ = await log_in(client)
        _ = await submit_code(client)
        home = await client.get("/")

    assert path_of(home) == TWO_FACTOR_FORM_PATH

"""The second step of a client speaking JSON, served: a JSON login, then a code in JSON.

The fixture's ``api`` firewall signs a client in with a JSON document and asks
for the code the same way: a path the pending sign-in may not use yet answers
``401`` naming the providers a code is owed for, a code that failed ``401`` with
its public message, and the code that finishes the sign-in ``200``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.fixtures.two_factor_firewalls.config import JSON_ENV, PASSWORD
from tests.support.providers import CODE
from tests.support.served import served_application, serving
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's application with its JSON firewall."""
    async with serving(served_application(JSON_ENV)) as served:
        yield served


async def _logged_in(client: httpx.AsyncClient, username: str = "ada") -> httpx.Response:
    return await client.post("/api/login", json={"username": username, "password": PASSWORD})


async def _code(client: httpx.AsyncClient, code: str) -> httpx.Response:
    return await client.post("/api/2fa_check", json={"_auth_code": code})


async def test_the_json_login_reaches_its_endpoint_with_the_sign_in_pending(
    client: httpx.AsyncClient,
) -> None:
    login = await _logged_in(client)

    assert login.status_code == 200
    assert login.json() == {"user": "ada"}


async def test_a_pending_sign_in_is_told_which_providers_a_code_is_owed_for(
    client: httpx.AsyncClient,
) -> None:
    _ = await _logged_in(client)

    refused = await client.get("/api/me")

    assert refused.status_code == 401
    assert refused.json() == {"error": "two_factor_required", "providers": ["totp"]}


async def test_a_wrong_code_is_answered_with_its_public_message(
    client: httpx.AsyncClient,
) -> None:
    _ = await _logged_in(client)

    failed = await _code(client, "000000")

    assert failed.status_code == 401
    assert failed.json() == {
        "error": "two_factor_failed",
        "message": InvalidTwoFactorCodeError.MESSAGE_KEY,
    }


async def test_the_right_code_finishes_the_sign_in(client: httpx.AsyncClient) -> None:
    _ = await _logged_in(client)

    finished = await _code(client, CODE)
    me = await client.get("/api/me")

    assert finished.status_code == 200
    assert finished.json() == {"two_factor_complete": True}
    assert me.status_code == 200
    assert me.json()["proofs"] == ["otp", "pwd"]


async def test_a_client_with_no_second_factor_is_signed_in_by_the_password_alone(
    client: httpx.AsyncClient,
) -> None:
    _ = await _logged_in(client, "eve")

    me = await client.get("/api/me")

    assert me.status_code == 200
    assert me.json()["proofs"] == ["pwd"]

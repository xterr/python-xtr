"""A backup code submitted by a client speaking JSON, for a provider that sends its code first.

The fixture's ``api`` firewall signs a client in with a JSON document. Here the
provider ``ada`` enrolled in sends its code before it can check one, and a
client speaking JSON is never shown the form that would send it: a backup code
submitted at once finishes the sign-in as any code does, the provider never
prepared.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

import pytest

from tests.fixtures.two_factor_firewalls.config import JSON_BACKUP_CODES_ENV, PASSWORD
from tests.fixtures.two_factor_firewalls.listeners import SUCCESSFUL_LOGINS
from tests.support.providers import CODE, FakeProvider
from tests.support.served import (
    TWO_FACTOR_FORM_PATH,
    log_in,
    served_application,
    serving,
    submit_code,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    import httpx

pytestmark = pytest.mark.anyio

#: A code nobody accepts.
_WRONG_CODE: Final = "000000"

#: How many codes the ``api`` firewall lets an account submit in a window.
_API_CODE_LIMIT: Final = 5


@pytest.fixture
def totp() -> FakeProvider:
    """The provider ``ada`` enrolled in, sending its code before it checks one."""
    return FakeProvider(preparation=True)


@pytest.fixture
async def client(totp: FakeProvider) -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture's JSON firewall, beside backup codes."""
    SUCCESSFUL_LOGINS.clear()
    async with serving(
        served_application(JSON_BACKUP_CODES_ENV),
        {(FakeProvider, "totp"): totp},
    ) as served:
        yield served


async def _issued(client: httpx.AsyncClient) -> list[str]:
    """Sign ada in through the form, issue her backup codes, sign her out; return them."""
    _ = await log_in(client)
    _ = await client.get(TWO_FACTOR_FORM_PATH)
    _ = await submit_code(client, CODE)
    issued = await client.post("/account/backup-codes")
    assert issued.status_code == 200, issued.text
    _ = await client.get("/logout")
    return cast("dict[str, list[str]]", issued.json())["codes"]


async def _logged_in_over_json(client: httpx.AsyncClient) -> None:
    login = await client.post("/api/login", json={"username": "ada", "password": PASSWORD})
    assert login.status_code == 200, login.text


async def _code(client: httpx.AsyncClient, code: str) -> httpx.Response:
    return await client.post("/api/2fa_check", json={"_auth_code": code})


async def test_a_backup_code_finishes_a_sign_in_its_provider_never_prepared(
    client: httpx.AsyncClient,
    totp: FakeProvider,
) -> None:
    codes = await _issued(client)
    totp.prepared.clear()
    SUCCESSFUL_LOGINS.clear()
    await _logged_in_over_json(client)

    finished = await _code(client, codes[0])
    me = await client.get("/api/me")

    assert finished.status_code == 200, finished.text
    assert finished.json() == {"two_factor_complete": True}
    assert me.json()["proofs"] == ["otp", "pwd"]
    assert totp.prepared == []
    assert SUCCESSFUL_LOGINS[-1][0] == "api"
    assert SUCCESSFUL_LOGINS[-1][1] != "TwoFactorToken"


async def test_a_backup_code_finishing_the_sign_in_forgets_the_codes_counted(
    client: httpx.AsyncClient,
) -> None:
    codes = await _issued(client)
    await _logged_in_over_json(client)
    for _attempt in range(_API_CODE_LIMIT - 1):
        _ = await _code(client, _WRONG_CODE)
    _ = await _code(client, codes[0])
    await _logged_in_over_json(client)

    # Counted, the next code would be one over the limit, and refused unchecked.
    finished = await _code(client, codes[1])

    assert finished.status_code == 200, finished.text

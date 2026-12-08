"""The factory seam a third-party bundle extends the security family through.

A fake bundle prepends an authenticator factory (key ``fake_oauth2``) and a
token-handler factory onto the security config; an application configures a
firewall with the fake authenticator, requests authenticate through it, its
scope gates a route, and ``debug:firewall`` lists the firewall. No xtr-security
code knows the fake — the seam is proven open (S-1, S-2).

The same bundle prepends a second-step factory contributing a firewall listener
at ``-220``: it answers on the firewall listing its configuration, behind the
application's own step at ``-200`` and ahead of the access step at ``-255``;
a firewall without it runs no such step, and ``debug:firewall`` lists it in
the chain where it runs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest

from tests.fixtures.seam_app.app import app, kernel
from tests.fixtures.seam_app.factories import ASKS_FOR_THE_STEP, RAN_BEFORE, STEP_MARKER
from tests.fixtures.seam_app.listeners import APPLICATION_STEP

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the seam fixture app inside its lifespan."""
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as opened:
            yield opened


async def test_the_fake_authenticator_authenticates_a_request(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/ping", headers={"authorization": "Bearer granted"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_the_fake_authenticator_challenges_without_a_token(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/api/ping")

    assert response.status_code == 401
    assert 'realm="fake"' in response.headers["www-authenticate"]


async def test_the_fake_handler_rejects_an_unknown_token(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/ping", headers={"authorization": "Bearer denied"})

    assert response.status_code == 401
    assert response.json() == {
        "error": "invalid_token",
        "error_description": "Invalid credentials.",
    }


async def test_the_fakes_scope_gates_a_route(client: httpx.AsyncClient) -> None:
    granted = await client.get("/api/scoped", headers={"authorization": "Bearer granted"})

    assert granted.status_code == 200


async def test_debug_firewall_lists_the_seam_firewall() -> None:
    from xtr_console import Application, CommandTester
    from xtr_dependency_injection.testing import boot_for_test

    async with await boot_for_test(kernel) as booted:
        application = await booted.container.get(Application)
        tester = CommandTester(application, "debug:firewall")
        exit_code = await tester.execute()

    assert exit_code == 0
    assert "api" in tester.display


async def test_the_contributed_listener_answers_on_its_firewall_ahead_of_access_control(
    client: httpx.AsyncClient,
) -> None:
    # No token: had the access step decided the request first, it would be refused.
    response = await client.get("/api/ping", headers={ASKS_FOR_THE_STEP: "yes"})

    assert response.status_code == 200
    assert response.headers[STEP_MARKER] == "api:two-step"


async def test_the_contributed_listener_runs_after_the_applications_own_step(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/api/ping", headers={ASKS_FOR_THE_STEP: "yes"})

    assert response.headers[RAN_BEFORE] == APPLICATION_STEP


async def test_a_firewall_without_the_authenticator_runs_no_contributed_listener(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get(
        "/other/ping",
        headers={"authorization": "Bearer granted", ASKS_FOR_THE_STEP: "yes"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert STEP_MARKER not in response.headers


async def test_debug_firewall_lists_the_contributed_listener_where_it_runs() -> None:
    from xtr_console import Application, CommandTester
    from xtr_dependency_injection.testing import boot_for_test

    async with await boot_for_test(kernel) as booted:
        application = await booted.container.get(Application)
        tester = CommandTester(application, "debug:firewall")
        exit_code = await tester.execute(["api"])

    listed = tester.display.split("Listeners", 1)[1]
    assert exit_code == 0
    assert "-220" in listed
    assert (
        listed.index("ApplicationStepListener")
        < listed.index("FakeTwoStepListener")
        < listed.index("AccessListener")
    )

"""A failure in a served firewall's chain that nothing answers: announced once, logged once.

The user store behind the firewall is down, so loading the user a bearer token
names raises an error no security listener owns. The request lifecycle is the
one place that announces it, whatever raised it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
from fastapi import FastAPI
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_logging_contracts import EXCEPTION_KEY

from tests.fixtures.failing_provider_app import listeners, services
from xtr_security.bundle import SecurityBundle

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio


@pytest.fixture
async def answered() -> AsyncIterator[httpx.Response]:
    """Serve one request whose user cannot be loaded, and hand back its answer."""
    listeners.ANNOUNCED.clear()
    services.CAPTURED.clear()
    app = FastAPI()

    @app.get("/api/me")
    async def me() -> dict[str, str]:
        return {"reached": "the route"}

    setup(
        app,
        Kernel(
            "tests.fixtures.failing_provider_app",
            env="test",
            bundles={SecurityBundle: {"all": True}},
        ),
    )
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield await client.get("/api/me", headers={"authorization": "Bearer alice"})


async def test_the_failure_is_answered_500(answered: httpx.Response) -> None:
    assert answered.status_code == 500


@pytest.mark.usefixtures("answered")
async def test_the_failure_is_announced_once() -> None:
    assert [type(failure) for failure in listeners.ANNOUNCED] == [RuntimeError]


@pytest.mark.usefixtures("answered")
async def test_the_failure_is_logged_once() -> None:
    logged = [
        record
        for record in services.CAPTURED[-1].records
        if isinstance(record.context.get(EXCEPTION_KEY), RuntimeError)
    ]

    assert len(logged) == 1

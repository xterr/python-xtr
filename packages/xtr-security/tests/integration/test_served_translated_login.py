"""A JSON login's failure answered in the client's language, from the shipped translations.

The French text is the shipped ``security.fr.xlf``'s own; the German one is the application's,
overriding the shipped German translation; English is the message itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest
from fastapi import FastAPI
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_translation.bundle import TranslationBundle

from xtr_security.bundle import SecurityBundle

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve the fixture application inside its lifespan."""
    app = FastAPI()
    setup(
        app,
        Kernel(
            "tests.fixtures.translated_login_app",
            env="test",
            bundles={SecurityBundle: {"all": True}, TranslationBundle: {"all": True}},
        ),
    )
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as opened:
            yield opened


async def _refused(client: httpx.AsyncClient, language: str) -> httpx.Response:
    return await client.post(
        "/api/login",
        json={"username": "ada", "password": "wrong"},
        headers={"Accept-Language": language},
    )


@pytest.mark.parametrize(
    ("language", "error"),
    [
        ("fr", "Identifiants invalides."),
        ("de", "Die Anmeldedaten stimmen nicht."),
        ("en", "Invalid credentials."),
        ("ja", "Invalid credentials."),
    ],
)
async def test_a_failed_login_is_answered_in_the_clients_language(
    client: httpx.AsyncClient, language: str, error: str
) -> None:
    response = await _refused(client, language)

    assert response.status_code == 401
    assert response.json() == {"error": error}


async def test_an_unknown_user_reads_the_same_as_a_wrong_password(
    client: httpx.AsyncClient,
) -> None:
    response = await client.post(
        "/api/login",
        json={"username": "nobody", "password": "wrong"},
        headers={"Accept-Language": "fr"},
    )

    assert response.json() == {"error": "Identifiants invalides."}


def test_translation_installed_but_not_listed_stays_off() -> None:
    compiled = Kernel(
        "tests.fixtures.form_login_app",
        env="test",
        bundles={SecurityBundle: {"all": True}},
    ).build()

    active = {report.name for report in compiled.report.bundles if report.state == "active"}

    assert "security" in active
    assert "translation" not in active

"""A served application translating each response into the locale its request settles on."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import httpx
import pytest
from fastapi import APIRouter, FastAPI
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_http_kernel.routing import RouteLocale
from xtr_translation_contracts import (
    TranslatorInterface,  # noqa: TC002 — Injected[...] is read at runtime
)

from xtr_translation.bundle import TranslationBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

pytestmark = pytest.mark.anyio


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/hello")
    async def hello(translator: Injected[TranslatorInterface]) -> dict[str, str]:
        await asyncio.sleep(0)  # let concurrent requests interleave
        return {"text": translator.trans("hello", {"%name%": "Ana"})}

    localized = APIRouter(prefix="/{_locale}", dependencies=[RouteLocale()])

    @localized.get("/hello")
    async def localized_hello(translator: Injected[TranslatorInterface]) -> dict[str, str]:
        return {"text": translator.trans("hello", {"%name%": "Ana"})}

    app.include_router(localized)
    setup(
        app,
        Kernel(
            "tests.fixtures.app_translation_served",
            env="test",
            bundles={HttpKernelBundle: {"all": True}, TranslationBundle: {"all": True}},
        ),
    )
    return app


@asynccontextmanager
async def _serving() -> AsyncGenerator[httpx.AsyncClient]:
    app = _application()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://served.test") as client:
            yield client


_FRENCH = "Bonjour Ana, bienvenue sur Bookshop"
_ENGLISH = "Hello Ana, welcome to Bookshop"


async def test_the_route_names_the_locale() -> None:
    async with _serving() as client:
        response = await client.get("/fr/hello", headers={"Accept-Language": "en"})

    assert response.json() == {"text": _FRENCH}
    assert response.headers["content-language"] == "fr"


async def test_the_header_picks_the_locale_and_the_response_varies_on_it() -> None:
    async with _serving() as client:
        response = await client.get("/hello", headers={"Accept-Language": "fr-CH, fr;q=0.9"})

    assert response.json() == {"text": _FRENCH}
    assert response.headers["content-language"] == "fr"
    assert "Accept-Language" in response.headers["vary"]


async def test_a_request_after_a_french_one_gets_the_default() -> None:
    async with _serving() as client:
        _ = await client.get("/fr/hello")
        response = await client.get("/hello")

    assert response.json() == {"text": _ENGLISH}


async def test_a_locale_the_application_lacks_is_not_found() -> None:
    async with _serving() as client:
        response = await client.get("/de/hello")

    assert response.status_code == 404


async def test_concurrent_requests_each_get_their_own_language() -> None:
    asked = ["fr", "en"] * 25
    async with _serving() as client:
        responses = await asyncio.gather(
            *(client.get("/hello", headers={"Accept-Language": locale}) for locale in asked)
        )

    expected = [_FRENCH if locale == "fr" else _ENGLISH for locale in asked]
    assert [response.json()["text"] for response in responses] == expected

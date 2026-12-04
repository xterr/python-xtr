"""Unit tests for :class:`xtr_http_kernel.routing.RouteLocale`, outside a container."""

from __future__ import annotations

from typing import cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request

from xtr_http_kernel.routing import RouteLocale


def _client() -> TestClient:
    app = FastAPI()

    @app.get("/{_locale}/state", dependencies=[RouteLocale()])  # noqa: FAST003 — RouteLocale reads it
    async def read_state(request: Request) -> dict[str, object]:
        state = cast("dict[str, object]", request.scope["state"])
        return {"locale": state["locale"], "vary": state["_vary_by_language"]}

    @app.get("/plain", dependencies=[RouteLocale()])
    async def plain(request: Request) -> dict[str, object]:
        state = cast("dict[str, object]", request.scope.get("state", {}))
        return {"locale": state.get("locale")}

    return TestClient(app)


def test_the_path_names_the_locale() -> None:
    assert _client().get("/fr_CH/state").json() == {"locale": "fr_CH", "vary": False}


def test_a_route_without_a_locale_is_left_alone() -> None:
    assert _client().get("/plain").json() == {"locale": None}


@pytest.mark.parametrize("locale", ["a" * 36, "e!n"])
def test_an_unusable_locale_is_not_found(locale: str) -> None:
    assert _client().get(f"/{locale}/state").status_code == 404

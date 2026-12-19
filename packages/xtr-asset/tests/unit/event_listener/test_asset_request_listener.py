from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
import pytest
from xtr_http_kernel import RequestEvent
from xtr_http_message import ServerRequest

from tests.support.dist import DIST
from tests.support.locators import locator
from tests.support.manifests import VITE_MANIFEST
from xtr_asset import AllowList, AssetResponder, CachePolicy, ManifestInterface, ViteManifest
from xtr_asset.bundle import AssetPackageDescriptions, PackageConfig
from xtr_asset.event_listener import AssetRequestListener
from xtr_asset.event_listener import asset_request_listener as listener_module

if TYPE_CHECKING:
    from starlette.responses import Response

pytestmark = pytest.mark.anyio

PROJECT_DIR = Path(__file__).resolve().parents[3]
"""The package's directory, which the fixture's relative root is read from."""

APP = (
    "app",
    PackageConfig(
        manifest=str(VITE_MANIFEST),
        root="tests/fixtures/dist",
        url_prefix="/build",
        cache="immutable",
    ),
)
PUBLIC = (
    "public",
    PackageConfig(
        root=str(DIST), url_prefix="build/public/", allow=("assets/*.css",), cache="no_store"
    ),
)
STATIC = ("static", PackageConfig(url_prefix="/static"))


def _listener(*packages: tuple[str, PackageConfig]) -> AssetRequestListener:
    manifests = locator(ManifestInterface, {"app": ViteManifest(VITE_MANIFEST, reload=False)})
    return AssetRequestListener(AssetPackageDescriptions(packages), manifests, str(PROJECT_DIR))


async def _answer(
    listener: AssetRequestListener,
    path: str,
    *,
    method: str = "GET",
    server_params: dict[str, object] | None = None,
) -> Response | None:
    """Return what ``listener`` answers a request for ``path`` with, if anything."""
    request = ServerRequest(
        method,
        f"http://assets.test{path}",
        server_params={"path": path, "root_path": ""} if server_params is None else server_params,
    )
    event = RequestEvent(request, {})
    await listener.on_request(event)
    return event.response


async def _served(answer: Response, path: str, root_path: str = "") -> httpx.Response:
    """Send ``answer`` the request for ``path``, as the kernel's lifecycle does."""
    transport = httpx.ASGITransport(app=answer, root_path=root_path)
    async with httpx.AsyncClient(transport=transport, base_url="http://assets.test") as client:
        return await client.get(path)


async def test_a_file_under_a_delivered_package_is_answered_with_it() -> None:
    answer = await _answer(_listener(APP), "/build/assets/main-A1.js")
    assert answer is not None

    response = await _served(answer, "/build/assets/main-A1.js")

    assert (response.status_code, response.content) == (
        200,
        await asyncio.to_thread((DIST / "assets" / "main-A1.js").read_bytes),
    )


async def test_a_head_request_under_a_delivered_package_is_answered() -> None:
    assert await _answer(_listener(APP), "/build/assets/main-A1.js", method="HEAD") is not None


async def test_a_request_that_does_not_read_is_left_to_the_application() -> None:
    assert await _answer(_listener(APP), "/build/assets/main-A1.js", method="POST") is None


@pytest.mark.parametrize("path", ["/page", "/build", "/buildings/main.js", "/static/app.css"])
async def test_a_path_under_no_delivered_package_is_left_to_the_application(path: str) -> None:
    assert await _answer(_listener(APP, STATIC), path) is None


async def test_a_request_no_server_described_is_left_to_the_application() -> None:
    answer = await _answer(_listener(APP), "/build/assets/main-A1.js", server_params={})

    assert answer is None


async def test_the_package_prefix_follows_the_path_the_application_is_served_at() -> None:
    answer = await _answer(
        _listener(APP),
        "/shop/build/assets/main-A1.js",
        server_params={"path": "/shop/build/assets/main-A1.js", "root_path": "/shop"},
    )
    assert answer is not None

    response = await _served(answer, "/shop/build/assets/main-A1.js", root_path="/shop")

    assert response.status_code == 200


async def test_the_package_with_the_longest_matching_prefix_answers() -> None:
    answer = await _answer(_listener(APP, PUBLIC), "/build/public/assets/main-A1.css")
    assert answer is not None

    response = await _served(answer, "/build/public/assets/main-A1.css")

    assert (response.status_code, response.headers["cache-control"]) == (200, "no-store")


async def test_each_package_is_handed_out_by_one_responder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built: list[Path] = []

    def counting(
        directory: Path, gate: ManifestInterface | AllowList, cache_policy: CachePolicy
    ) -> AssetResponder:
        built.append(directory)
        return AssetResponder(directory, gate, cache_policy)

    monkeypatch.setattr(listener_module, "AssetResponder", counting)
    listener = _listener(APP, PUBLIC)

    for path in ("/build/assets/main-A1.js", "/build/assets/main-A1.css", "/build/public/x.css"):
        _ = await _answer(listener, path)

    assert built == [PROJECT_DIR / "tests/fixtures/dist", DIST]

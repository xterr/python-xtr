from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import httpx
import pytest
from starlette.staticfiles import StaticFiles

from tests.support.dist import DIST
from tests.support.manifests import VITE_MANIFEST
from xtr_asset import AllowList, AssetResponder, CachePolicy, ManifestError, ViteManifest

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

NOSNIFF = "nosniff"
MAIN = DIST / "assets" / "main-A1.js"


def _responder(
    cache_policy: CachePolicy = CachePolicy.IMMUTABLE, directory: Path = DIST
) -> AssetResponder:
    """Hand out the files of the Vite manifest fixture from ``directory``."""
    return AssetResponder(directory, ViteManifest(VITE_MANIFEST, reload=False), cache_policy)


async def _request(
    responder: AssetResponder,
    path: str,
    headers: Mapping[str, str] | None = None,
    method: str = "GET",
) -> httpx.Response:
    transport = httpx.ASGITransport(app=responder)
    async with httpx.AsyncClient(transport=transport, base_url="http://assets.test") as client:
        return await client.request(method, path, headers=headers)


async def test_a_file_the_manifest_names_is_handed_out() -> None:
    response = await _request(_responder(), "/assets/main-A1.js")

    assert (response.status_code, response.content) == (
        200,
        await asyncio.to_thread(MAIN.read_bytes),
    )


@pytest.mark.parametrize(
    ("policy", "cache_control"),
    [
        (CachePolicy.IMMUTABLE, "public, max-age=31536000, immutable"),
        (CachePolicy.VALIDATORS, "no-cache"),
        (CachePolicy.NO_CACHE, "no-cache"),
        (CachePolicy.NO_STORE, "no-store"),
    ],
)
async def test_a_file_tells_browsers_how_long_to_keep_it(
    policy: CachePolicy, cache_control: str
) -> None:
    response = await _request(_responder(policy), "/assets/main-A1.js")

    assert response.headers["cache-control"] == cache_control


@pytest.mark.parametrize(
    ("policy", "validators"),
    [
        (CachePolicy.IMMUTABLE, (True, True)),
        (CachePolicy.VALIDATORS, (True, True)),
        (CachePolicy.NO_CACHE, (False, False)),
        (CachePolicy.NO_STORE, (False, False)),
    ],
)
async def test_only_a_file_kept_until_it_changes_says_which_version_it_is(
    policy: CachePolicy, validators: tuple[bool, bool]
) -> None:
    response = await _request(_responder(policy), "/assets/main-A1.js")

    assert ("etag" in response.headers, "last-modified" in response.headers) == validators


async def test_a_file_forbids_guessing_its_media_type() -> None:
    response = await _request(_responder(), "/assets/main-A1.js")

    assert response.headers["x-content-type-options"] == NOSNIFF


async def test_a_file_the_manifest_does_not_name_is_refused_though_it_exists(
    tmp_path: Path,
) -> None:
    (tmp_path / "assets").mkdir()
    _ = await asyncio.to_thread((tmp_path / "assets" / "main-A1.js").write_text, "main")
    _ = await asyncio.to_thread((tmp_path / "secrets.txt").write_text, "secret")

    response = await _request(_responder(directory=tmp_path), "/secrets.txt")

    assert (response.status_code, response.text, response.headers["x-content-type-options"]) == (
        404,
        "Not Found",
        NOSNIFF,
    )


async def test_only_a_path_the_gate_lets_through_reaches_the_filesystem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    looked_up: list[str] = []

    def recording(responder: StaticFiles, path: str) -> tuple[str, os.stat_result | None]:
        looked_up.append(path)
        return StaticFiles.lookup_path(responder, path)

    monkeypatch.setattr(AssetResponder, "lookup_path", recording)
    responder = _responder()

    refused = await _request(responder, "/src/main.ts")
    served = await _request(responder, "/assets/main-A1.js")

    assert (refused.status_code, served.status_code, looked_up) == (
        404,
        200,
        ["assets/main-A1.js"],
    )


@pytest.mark.parametrize(
    "path", ["/%2e%2e/%2e%2e/%2e%2e/pyproject.toml", "/assets/%2e%2e/%2e%2e/%2e%2e/%2e%2e/LICENSE"]
)
async def test_a_path_leaving_the_directory_is_refused_even_by_a_list_allowing_everything(
    path: str,
) -> None:
    responder = AssetResponder(DIST, AllowList(("*",)), CachePolicy.NO_CACHE)

    response = await _request(responder, path)

    assert (response.status_code, response.headers["x-content-type-options"]) == (404, NOSNIFF)


async def test_a_directory_is_never_listed() -> None:
    responder = AssetResponder(DIST, AllowList(("*",)), CachePolicy.NO_CACHE)

    response = await _request(responder, "/assets/")

    assert (response.status_code, response.headers["x-content-type-options"]) == (404, NOSNIFF)


async def test_a_file_the_build_named_but_did_not_write_is_not_found() -> None:
    response = await _request(_responder(), "/assets/logo-E5.svg")

    assert (response.status_code, response.headers["x-content-type-options"]) == (404, NOSNIFF)


async def test_an_unchanged_file_is_answered_not_modified() -> None:
    responder = _responder()
    first = await _request(responder, "/assets/main-A1.js")

    response = await _request(
        responder, "/assets/main-A1.js", headers={"if-none-match": first.headers["etag"]}
    )

    assert (
        response.status_code,
        response.headers["x-content-type-options"],
        response.headers["cache-control"],
    ) == (304, NOSNIFF, "public, max-age=31536000, immutable")


async def test_a_file_without_validators_is_handed_out_whole_every_time() -> None:
    response = await _request(
        _responder(CachePolicy.NO_CACHE), "/assets/main-A1.js", headers={"if-none-match": "*"}
    )

    assert response.status_code == 200


async def test_a_range_of_a_file_is_handed_out_alone() -> None:
    response = await _request(_responder(), "/assets/main-A1.js", headers={"range": "bytes=0-3"})

    assert (
        response.status_code,
        response.content,
        response.headers["x-content-type-options"],
    ) == (206, (await asyncio.to_thread(MAIN.read_bytes))[:4], NOSNIFF)


async def test_a_range_on_condition_of_a_validator_the_file_lacks_hands_out_the_whole_file() -> (
    None
):
    response = await _request(
        _responder(CachePolicy.NO_STORE),
        "/assets/main-A1.js",
        headers={"range": "bytes=0-3", "if-range": '"0123"'},
    )

    assert (response.status_code, response.content) == (
        200,
        await asyncio.to_thread(MAIN.read_bytes),
    )


async def test_a_head_request_gets_the_head_alone() -> None:
    response = await _request(_responder(), "/assets/main-A1.js", method="HEAD")

    assert (response.status_code, response.content, response.headers["content-length"]) == (
        200,
        b"",
        str((await asyncio.to_thread(MAIN.stat)).st_size),
    )


async def test_a_method_that_reads_nothing_is_refused() -> None:
    response = await _request(_responder(), "/assets/main-A1.js", method="POST")

    assert (response.status_code, response.headers["x-content-type-options"]) == (405, NOSNIFF)


async def test_an_allow_list_hands_out_the_files_it_matches() -> None:
    responder = AssetResponder(DIST, AllowList(("assets/*.css",)), CachePolicy.NO_STORE)

    stylesheet = await _request(responder, "/assets/main-A1.css")
    script = await _request(responder, "/assets/main-A1.js")

    assert (stylesheet.status_code, script.status_code) == (200, 404)


async def test_a_directory_not_built_yet_fails_loudly(tmp_path: Path) -> None:
    responder = AssetResponder(tmp_path / "dist", AllowList(("*",)), CachePolicy.NO_CACHE)

    with pytest.raises(RuntimeError, match="does not exist"):
        _ = await _request(responder, "/robots.txt")


async def test_a_manifest_not_built_yet_fails_loudly(tmp_path: Path) -> None:
    responder = AssetResponder(
        DIST, ViteManifest(tmp_path / "manifest.json", reload=False), CachePolicy.IMMUTABLE
    )

    with pytest.raises(ManifestError, match="build the assets first"):
        _ = await _request(responder, "/assets/main-A1.js")

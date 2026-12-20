from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import (
    EmptyVersionStrategy,
    InvalidArgumentError,
    ManifestVersionStrategy,
    NullContext,
    StaticVersionStrategy,
    UrlPackage,
    ViteManifest,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio

PLAIN = NullContext("", secure=False)
SECURE = NullContext("", secure=True)


def _package(base_urls: Sequence[str], context: NullContext = PLAIN) -> UrlPackage:
    return UrlPackage(base_urls, EmptyVersionStrategy(), context)


async def test_a_path_is_versioned_under_the_base_url() -> None:
    strategy = ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False))
    package = UrlPackage(["https://cdn.example.com/build"], strategy, PLAIN)

    url = await package.url("src/main.ts")

    assert url == "https://cdn.example.com/build/assets/main-A1.js"


async def test_a_base_url_ending_in_a_slash_is_not_doubled() -> None:
    url = await _package(["https://cdn.example.com/build/"]).url("app.css")

    assert url == "https://cdn.example.com/build/app.css"


async def test_a_root_relative_path_is_joined_with_one_slash() -> None:
    package = UrlPackage(["https://cdn.example.com"], StaticVersionStrategy("v1"), PLAIN)

    url = await package.url("/app.css")

    assert url == "https://cdn.example.com/app.css?v1"


async def test_a_protocol_relative_base_url_stays_protocol_relative() -> None:
    url = await _package(["//cdn.example.com"]).url("app.css")

    assert url == "//cdn.example.com/app.css"


@pytest.mark.parametrize(
    "path",
    ["https://other.example.com/app.css", "//other.example.com/app.css", "data:,x", "mailto:a@b.c"],
)
async def test_an_absolute_url_passes_through_unversioned(path: str) -> None:
    package = UrlPackage(["https://cdn.example.com"], StaticVersionStrategy("v1"), PLAIN)

    url = await package.url(path)

    assert url == path


async def test_an_absolute_version_is_returned_as_is() -> None:
    strategy = StaticVersionStrategy("v1", version_format="https://other.example.com/{path}")
    package = UrlPackage(["https://cdn.example.com"], strategy, PLAIN)

    url = await package.url("app.css")

    assert url == "https://other.example.com/app.css"


# "c.js" hashes to the first of two base URLs and "a.js" to the second.


async def test_without_a_secure_context_every_base_url_is_used() -> None:
    package = _package(["http://a.example.com", "https://b.example.com"])

    urls = (await package.url("c.js"), await package.url("a.js"))

    assert urls == ("http://a.example.com/c.js", "https://b.example.com/a.js")


async def test_in_a_secure_context_only_the_https_base_urls_are_used() -> None:
    package = _package(["http://a.example.com", "https://b.example.com"], SECURE)

    url = await package.url("c.js")

    assert url == "https://b.example.com/c.js"


async def test_in_a_secure_context_a_protocol_relative_base_url_counts_as_secure() -> None:
    package = _package(["http://a.example.com", "//b.example.com"], SECURE)

    url = await package.url("c.js")

    assert url == "//b.example.com/c.js"


async def test_the_scheme_of_a_secure_base_url_is_read_whatever_its_case() -> None:
    package = _package(["http://a.example.com", "HTTPS://b.example.com"], SECURE)

    url = await package.url("c.js")

    assert url == "HTTPS://b.example.com/c.js"


async def test_in_a_secure_context_the_path_picks_among_the_secure_base_urls() -> None:
    package = _package(
        ["http://a.example.com", "https://b.example.com", "https://c.example.com"], SECURE
    )

    urls = (await package.url("c.js"), await package.url("a.js"))

    assert urls == ("https://b.example.com/c.js", "https://c.example.com/a.js")


async def test_in_a_secure_context_with_no_secure_base_url_every_one_is_used() -> None:
    url = await _package(["http://a.example.com"], SECURE).url("c.js")

    assert url == "http://a.example.com/c.js"


async def test_a_fragment_does_not_move_a_path_to_another_base_url() -> None:
    # "icons.svg#user" alone would hash to the first base URL, "icons.svg" to the second.
    package = _package(["https://a.example.com", "https://b.example.com"])

    url = await package.url("icons.svg#user")

    assert url == "https://b.example.com/icons.svg#user"


async def test_the_version_is_the_one_the_strategy_gives() -> None:
    package = UrlPackage(["https://cdn.example.com"], StaticVersionStrategy("v1"), PLAIN)

    version = await package.version("app.css")

    assert version == "v1"


async def test_the_base_url_is_prefixed_but_never_versioned() -> None:
    strategy = ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False))
    package = UrlPackage(["https://cdn.example.com/build"], strategy, PLAIN)

    base_url = await package.base_url("assets/main-A1.js")

    assert base_url == "https://cdn.example.com/build/assets/main-A1.js"


async def test_the_base_url_of_an_absolute_url_is_the_url() -> None:
    base_url = await _package(["https://cdn.example.com"]).base_url("data:,x")

    assert base_url == "data:,x"


def test_it_needs_at_least_one_base_url() -> None:
    with pytest.raises(InvalidArgumentError, match="at least one base URL"):
        _ = _package([])


@pytest.mark.parametrize(
    "base_url", ["cdn.example.com", "localhost:8080", "/build", "https://", "//"]
)
def test_a_base_url_naming_no_host_is_refused(base_url: str) -> None:
    with pytest.raises(InvalidArgumentError, match=re.escape(f'"{base_url}"')):
        _ = _package(["https://cdn.example.com", base_url])


def test_a_lone_base_url_is_refused_rather_than_read_letter_by_letter() -> None:
    with pytest.raises(InvalidArgumentError, match="sequence of base URLs"):
        _ = _package("https://cdn.example.com")

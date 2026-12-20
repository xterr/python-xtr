from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_clock import MockClock
from xtr_http_kernel.data_collector import RequestTrace

from tests.support.locators import locator
from tests.support.manifests import VITE_MANIFEST
from xtr_asset import (
    EntryNotFoundError,
    ManifestInterface,
    ManifestVersionStrategy,
    NullContext,
    Packages,
    PathPackage,
    ViteManifest,
)
from xtr_asset.data_collector import RenderedEntry, TraceableEntryTagRenderer
from xtr_asset.entry import DevServer, EntryTagRenderer, RenderedTags

if TYPE_CHECKING:
    from collections.abc import Mapping

pytestmark = pytest.mark.anyio

NO_ATTRIBUTES: Final[Mapping[str, str | bool | None]] = {}
DEV_ORIGIN: Final = "http://127.0.0.1:5173"
MAIN_SCRIPTS: Final = (
    (
        '<script type="module" src="/build/assets/main-A1.js" integrity="sha384-TEST"'
        ' crossorigin="anonymous"></script>'
    ),
    '<link rel="modulepreload" href="/build/assets/vendor-C3.js">',
    '<link rel="modulepreload" href="/build/assets/shared-B2.js">',
)
MAIN_LINKS: Final = (
    '<link rel="stylesheet" href="/build/assets/main-A1.css">',
    '<link rel="stylesheet" href="/build/assets/shared-B2.css">',
)


def _renderer(dev_server: DevServer | None = None) -> EntryTagRenderer:
    """Render the entries of the package ``app``, the default one, in debug mode."""
    manifest = ViteManifest(VITE_MANIFEST, reload=False)
    app = PathPackage("/build", ManifestVersionStrategy(manifest), NullContext("", secure=False))
    return EntryTagRenderer(
        Packages(app, {"app": app}),
        locator(ManifestInterface, {"app": manifest}),
        locator(DevServer, {"app": dev_server} if dev_server is not None else {}),
        debug=True,
    )


def _traced(
    dev_server: DevServer | None = None,
) -> tuple[TraceableEntryTagRenderer, RequestTrace[RenderedEntry]]:
    trace: RequestTrace[RenderedEntry] = RequestTrace("test_asset_entries")
    trace.begin()
    return TraceableEntryTagRenderer(_renderer(dev_server), trace), trace


def _running_dev_server() -> DevServer:
    """A dev server taken to run without asking it."""
    return DevServer(DEV_ORIGIN, "/build", probe_enabled=False, clock=MockClock())


def test_it_stands_in_for_the_renderer_it_decorates() -> None:
    renderer, _ = _traced()

    assert isinstance(renderer, EntryTagRenderer)


async def test_the_scripts_are_those_the_decorated_renderer_writes() -> None:
    renderer, _ = _traced()

    scripts = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == "\n".join(MAIN_SCRIPTS)


async def test_the_scripts_of_an_entry_are_noted_tag_by_tag() -> None:
    renderer, trace = _traced()

    _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert trace.entries() == (RenderedEntry("script", "src/main.ts", None, MAIN_SCRIPTS, None),)


async def test_the_links_of_an_entry_are_noted_under_the_package_named() -> None:
    renderer, trace = _traced()

    links = await renderer.link_tags("src/main.ts", RenderedTags(), "app", NO_ATTRIBUTES)

    assert links == "\n".join(MAIN_LINKS)
    assert trace.entries() == (RenderedEntry("link", "src/main.ts", "app", MAIN_LINKS, None),)


async def test_an_entry_loaded_from_a_running_dev_server_is_noted_with_its_origin() -> None:
    renderer, trace = _traced(_running_dev_server())

    _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert [entry.dev_server for entry in trace.entries()] == [DEV_ORIGIN]


async def test_an_entry_whose_tags_the_response_has_already_is_noted_with_none() -> None:
    renderer, trace = _traced()
    rendered = RenderedTags()
    _ = await renderer.script_tags("src/main.ts", rendered, None, NO_ATTRIBUTES)

    _ = await renderer.script_tags("src/main.ts", rendered, None, NO_ATTRIBUTES)

    assert [entry.tags for entry in trace.entries()] == [MAIN_SCRIPTS, ()]


async def test_an_entry_that_fails_is_not_noted_and_raises_unchanged() -> None:
    renderer, trace = _traced()

    with pytest.raises(EntryNotFoundError):
        _ = await renderer.script_tags("src/nope.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert trace.entries() == ()


async def test_outside_a_profiled_request_no_script_is_noted() -> None:
    trace: RequestTrace[RenderedEntry] = RequestTrace("test_asset_entries")
    renderer = TraceableEntryTagRenderer(_renderer(), trace)

    _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert trace.entries() == ()


async def test_outside_a_profiled_request_the_links_are_written_unnoted() -> None:
    trace: RequestTrace[RenderedEntry] = RequestTrace("test_asset_entries")
    renderer = TraceableEntryTagRenderer(_renderer(), trace)

    links = await renderer.link_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert (links, trace.entries()) == ("\n".join(MAIN_LINKS), ())


async def test_the_running_dev_server_is_the_one_the_decorated_renderer_names() -> None:
    dev_server = _running_dev_server()
    renderer, _ = _traced(dev_server)

    assert await renderer.running_dev_server("app") is dev_server

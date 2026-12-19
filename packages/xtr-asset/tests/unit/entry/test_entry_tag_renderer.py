from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock

from tests.support.locators import locator
from tests.support.manifests import VITE_MANIFEST
from tests.support.sockets import closed_port
from xtr_asset import (
    EmptyVersionStrategy,
    EntryNotFoundError,
    ManifestError,
    ManifestInterface,
    ManifestVersionStrategy,
    NullContext,
    PackageNotFoundError,
    Packages,
    PathPackage,
    ViteManifest,
)
from xtr_asset.entry import DevServer, EntryTagRenderer, RenderedTags

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

AT_THE_ROOT = NullContext("", secure=False)
NO_ATTRIBUTES: Mapping[str, str | bool | None] = {}

MAIN_LINKS = (
    '<link rel="stylesheet" href="/build/assets/main-A1.css">\n'
    '<link rel="stylesheet" href="/build/assets/shared-B2.css">'
)
MAIN_SCRIPTS = (
    '<script type="module" src="/build/assets/main-A1.js" integrity="sha384-TEST"'
    ' crossorigin="anonymous"></script>\n'
    '<link rel="modulepreload" href="/build/assets/vendor-C3.js">\n'
    '<link rel="modulepreload" href="/build/assets/shared-B2.js">'
)
DEV_SCRIPTS = (
    '<script type="module" src="http://127.0.0.1:5173/build/@vite/client"></script>\n'
    '<script type="module" src="http://127.0.0.1:5173/build/src/main.ts"></script>'
)


def _renderer(
    manifest: ManifestInterface | None = None,
    dev_server: DevServer | None = None,
    *,
    debug: bool = False,
) -> EntryTagRenderer:
    """Render the entries of the package ``app``, at ``/build``, the default one."""
    read = manifest or ViteManifest(VITE_MANIFEST, reload=False)
    app = PathPackage("/build", ManifestVersionStrategy(read), AT_THE_ROOT)
    static = PathPackage("/static", EmptyVersionStrategy(), AT_THE_ROOT)
    return EntryTagRenderer(
        Packages(app, {"app": app, "static": static}),
        locator(ManifestInterface, {"app": read}),
        locator(DevServer, {"app": dev_server} if dev_server is not None else {}),
        debug=debug,
    )


def _running_dev_server() -> DevServer:
    """A dev server taken to run without asking it."""
    return DevServer("http://127.0.0.1:5173", "/build", probe_enabled=False, clock=MockClock())


async def _stopped_dev_server() -> DevServer:
    """A dev server refusing every connection."""
    origin = f"http://127.0.0.1:{await closed_port()}"
    return DevServer(origin, "/build", probe_enabled=True, clock=MockClock())


async def test_the_links_of_an_entry_are_its_stylesheets_then_those_of_its_imports() -> None:
    links = await _renderer().link_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert links == MAIN_LINKS


async def test_the_scripts_of_an_entry_are_its_module_then_its_imports_preloaded() -> None:
    scripts = await _renderer().script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == MAIN_SCRIPTS


async def test_a_chunk_loaded_only_lazily_is_not_preloaded() -> None:
    scripts = await _renderer().script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert "lazy-D4" not in scripts


async def test_a_named_package_renders_the_same_entry_the_same() -> None:
    scripts = await _renderer().script_tags("src/main.ts", RenderedTags(), "app", NO_ATTRIBUTES)

    assert scripts == MAIN_SCRIPTS


async def test_a_url_already_rendered_for_the_response_is_not_rendered_again() -> None:
    renderer, rendered = _renderer(), RenderedTags()
    _ = await renderer.script_tags("src/main.ts", rendered, None, NO_ATTRIBUTES)

    assert await renderer.script_tags("src/main.ts", rendered, None, NO_ATTRIBUTES) == ""


async def test_each_response_renders_its_own_tags() -> None:
    renderer = _renderer()
    _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES) == (
        MAIN_SCRIPTS
    )


async def test_the_attributes_given_go_on_every_tag() -> None:
    scripts = await _renderer().script_tags("src/main.ts", RenderedTags(), None, {"nonce": "abc"})

    assert [line.count(' nonce="abc"') for line in scripts.splitlines()] == [1, 1, 1]


async def test_the_attributes_given_are_escaped() -> None:
    links = await _renderer().link_tags(
        "src/main.ts", RenderedTags(), None, {"title": '"><script>'}
    )

    assert links.splitlines()[0] == (
        '<link rel="stylesheet" href="/build/assets/main-A1.css" title="&#34;&gt;&lt;script&gt;">'
    )


async def test_a_crossorigin_given_is_kept_beside_the_integrity() -> None:
    scripts = await _renderer().script_tags(
        "src/main.ts", RenderedTags(), None, {"crossorigin": "use-credentials"}
    )

    assert scripts.splitlines()[0] == (
        '<script type="module" src="/build/assets/main-A1.js" integrity="sha384-TEST"'
        ' crossorigin="use-credentials"></script>'
    )


async def test_a_stylesheet_entry_is_linked_by_its_scripts() -> None:
    scripts = await _renderer().script_tags("src/style.css", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == '<link rel="stylesheet" href="/build/assets/style-F6.css">'


async def test_a_stylesheet_entry_is_linked_by_its_links_once() -> None:
    renderer, rendered = _renderer(), RenderedTags()

    tags = (
        await renderer.link_tags("src/style.css", rendered, None, NO_ATTRIBUTES),
        await renderer.script_tags("src/style.css", rendered, None, NO_ATTRIBUTES),
    )

    assert tags == ('<link rel="stylesheet" href="/build/assets/style-F6.css">', "")


async def test_a_stylesheet_carries_the_integrity_the_manifest_writes_for_it(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "manifest.json"
    _ = await asyncio.to_thread(
        manifest.write_text,
        '{"src/app.css": {"file": "assets/app-1.css", "isEntry": true, "integrity": "sha384-C"}}',
    )

    links = await _renderer(ViteManifest(manifest, reload=False)).link_tags(
        "src/app.css", RenderedTags(), None, NO_ATTRIBUTES
    )

    assert links == (
        '<link rel="stylesheet" href="/build/assets/app-1.css" integrity="sha384-C"'
        ' crossorigin="anonymous">'
    )


async def test_an_unknown_entry_is_refused_offering_the_entry_points() -> None:
    with pytest.raises(EntryNotFoundError) as caught:
        _ = await _renderer().script_tags("src/nope.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert caught.value.alternatives == ("src/main.ts", "src/style.css")


async def test_a_name_the_manifest_has_as_no_entry_point_is_refused() -> None:
    with pytest.raises(EntryNotFoundError, match=re.escape('"src/main.ts"')):
        _ = await _renderer().link_tags("_shared-B2.js", RenderedTags(), None, NO_ATTRIBUTES)


async def test_an_unknown_package_is_refused() -> None:
    with pytest.raises(PackageNotFoundError, match='"nope"'):
        _ = await _renderer().script_tags("src/main.ts", RenderedTags(), "nope", NO_ATTRIBUTES)


async def test_a_package_reading_no_manifest_has_no_entries() -> None:
    with pytest.raises(ManifestError, match='"static" asset package'):
        _ = await _renderer().script_tags("src/main.ts", RenderedTags(), "static", NO_ATTRIBUTES)


async def test_a_default_package_registered_under_no_name_has_no_entries() -> None:
    package = PathPackage("", EmptyVersionStrategy(), AT_THE_ROOT)
    renderer = EntryTagRenderer(
        Packages(package, {}),
        locator(ManifestInterface, {}),
        locator(DevServer, {}),
        debug=False,
    )

    with pytest.raises(ManifestError, match="default asset package"):
        _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)


async def test_a_manifest_not_built_yet_is_refused(tmp_path: Path) -> None:
    renderer = _renderer(ViteManifest(tmp_path / "manifest.json", reload=False))

    with pytest.raises(ManifestError, match="build the assets first"):
        _ = await renderer.link_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)


async def test_in_debug_mode_a_running_dev_server_serves_the_entry() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=True)

    scripts = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == DEV_SCRIPTS


async def test_the_dev_server_client_is_loaded_once_per_response() -> None:
    renderer, rendered = _renderer(dev_server=_running_dev_server(), debug=True), RenderedTags()
    _ = await renderer.script_tags("src/main.ts", rendered, None, NO_ATTRIBUTES)

    scripts = await renderer.script_tags("src/admin.ts", rendered, None, NO_ATTRIBUTES)

    assert scripts == (
        '<script type="module" src="http://127.0.0.1:5173/build/src/admin.ts"></script>'
    )


async def test_a_dev_server_needs_no_build(tmp_path: Path) -> None:
    renderer = _renderer(
        ViteManifest(tmp_path / "manifest.json", reload=False),
        _running_dev_server(),
        debug=True,
    )

    scripts = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == DEV_SCRIPTS


async def test_the_dev_server_injects_the_stylesheets_of_a_script_entry_itself() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=True)

    assert await renderer.link_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES) == ""


async def test_a_stylesheet_entry_is_linked_from_the_dev_server() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=True)

    links = await renderer.link_tags("src/style.css", RenderedTags(), None, NO_ATTRIBUTES)

    assert links == '<link rel="stylesheet" href="http://127.0.0.1:5173/build/src/style.css">'


async def test_a_stylesheet_entry_is_linked_by_its_scripts_from_the_dev_server() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=True)

    scripts = await renderer.script_tags("src/style.scss", RenderedTags(), None, {"nonce": "n"})

    assert scripts == (
        '<script type="module" src="http://127.0.0.1:5173/build/@vite/client" nonce="n">'
        "</script>\n"
        '<link rel="stylesheet" href="http://127.0.0.1:5173/build/src/style.scss" nonce="n">'
    )


async def test_a_stopped_dev_server_leaves_the_build_to_serve_the_entry() -> None:
    renderer = _renderer(dev_server=await _stopped_dev_server(), debug=True)

    scripts = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == MAIN_SCRIPTS


async def test_outside_debug_mode_the_build_serves_the_entry() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=False)

    scripts = await renderer.script_tags("src/main.ts", RenderedTags(), None, NO_ATTRIBUTES)

    assert scripts == MAIN_SCRIPTS


async def test_in_debug_mode_the_running_dev_server_of_the_default_package_is_named() -> None:
    dev_server = _running_dev_server()

    assert await _renderer(dev_server=dev_server, debug=True).running_dev_server() is dev_server


async def test_a_stopped_dev_server_is_not_the_one_entries_load_from() -> None:
    renderer = _renderer(dev_server=await _stopped_dev_server(), debug=True)

    assert await renderer.running_dev_server("app") is None


async def test_outside_debug_mode_no_dev_server_is_the_one_entries_load_from() -> None:
    renderer = _renderer(dev_server=_running_dev_server(), debug=False)

    assert await renderer.running_dev_server() is None


async def test_the_dev_server_of_an_unknown_package_is_refused() -> None:
    with pytest.raises(PackageNotFoundError, match='"nope"'):
        _ = await _renderer().running_dev_server("nope")

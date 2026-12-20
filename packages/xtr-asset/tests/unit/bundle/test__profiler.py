"""The panel is registered, and the registry and the renderer traced into it, while profiling."""

from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING, Final, cast, override

import pytest
from xtr_dependency_injection import Bundle, Kernel, as_bundle
from xtr_http_kernel.bundle import HttpKernelBundle, HttpKernelConfig, ProfilerConfig
from xtr_http_kernel.data_collector import ProfiledRequest
from xtr_http_kernel.profiler import Profiler
from xtr_http_message import ServerRequest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import EntryTagRenderer, Packages, RenderedTags
from xtr_asset.bundle import AssetBundle, AssetConfig, PackageConfig
from xtr_asset.data_collector import (
    AssetDataCollector,
    TraceableEntryTagRenderer,
    TraceablePackages,
)

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_dependency_injection import ContainerBuilder
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

_PROFILED: Final = ProfiledRequest(ServerRequest("GET", "/"), 200, {}, {})
_ASSETS: Final = AssetConfig(
    packages={"app": PackageConfig(manifest=str(VITE_MANIFEST), url_prefix="/build")}
)


def _kernel(profiles: Path, *, profiling: bool | None) -> Kernel:
    """A kernel of the asset bundle; with the http kernel's, its profiler on or off.

    ``None`` lists no http kernel bundle at all.
    """

    @as_bundle("asset_profiler_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(AssetConfig, lambda _: _ASSETS)
            if profiling is not None:
                profiler = ProfilerConfig(enabled=profiling, storage_path=str(profiles))
                builder.prepend_extension_config(
                    HttpKernelConfig, lambda _: HttpKernelConfig(profiler=profiler)
                )

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        AssetBundle: {"all": True},
        Configuring: {"all": True},
    }
    if profiling is not None:
        listed[HttpKernelBundle] = {"all": True}
    return Kernel("xtr_asset", env="test", bundles=listed, resources=())


async def test_with_the_profiler_on_the_panel_is_registered(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        profiler = await booted.container.get(Profiler)
        collector = await booted.container.get(AssetDataCollector)

        assert profiler.get("asset") is collector


async def test_with_the_profiler_on_the_registry_is_traced(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        packages = await booted.container.get(Packages)

    assert isinstance(packages, TraceablePackages)


async def test_with_the_profiler_on_the_entry_tag_renderer_is_traced(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        renderer = await booted.container.get(EntryTagRenderer)

    assert isinstance(renderer, TraceableEntryTagRenderer)


async def test_an_entry_rendered_while_profiled_reaches_the_panel(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        collector = await booted.container.get(AssetDataCollector)
        renderer = await booted.container.get(EntryTagRenderer)

        collector.begin_request()
        _ = await renderer.script_tags("src/main.ts", RenderedTags(), None, {})
        data = collector.late_collect(collector.collect(_PROFILED), _PROFILED)

    entries = cast("list[dict[str, object]]", data["entries"])
    assert [(entry["kind"], entry["entry"]) for entry in entries] == [("script", "src/main.ts")]


async def test_the_files_an_entry_loads_are_resolved_through_the_traced_registry(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        collector = await booted.container.get(AssetDataCollector)
        renderer = await booted.container.get(EntryTagRenderer)

        collector.begin_request()
        _ = await renderer.link_tags("src/main.ts", RenderedTags(), None, {})
        data = collector.collect(_PROFILED)

    lookups = cast("list[dict[str, object]]", data["lookups"])
    assert [(lookup["package"], lookup["answer"]) for lookup in lookups] == [
        ("app", "/build/assets/main-A1.css"),
        ("app", "/build/assets/shared-B2.css"),
    ]


@pytest.mark.parametrize("profiling", [False, None], ids=["profiler off", "no http kernel"])
async def test_without_profiling_no_panel_is_registered(
    tmp_path: Path, profiling: bool | None
) -> None:
    async with await _kernel(tmp_path, profiling=profiling).boot() as booted:
        registered = booted.container.has(AssetDataCollector)

    assert registered is False


@pytest.mark.parametrize("profiling", [False, None], ids=["profiler off", "no http kernel"])
async def test_without_profiling_nothing_is_traced(tmp_path: Path, profiling: bool | None) -> None:
    async with await _kernel(tmp_path, profiling=profiling).boot() as booted:
        services = (
            await booted.container.get(Packages),
            await booted.container.get(EntryTagRenderer),
        )

    assert [type(service) for service in services] == [Packages, EntryTagRenderer]


def test_registering_imports_neither_the_http_kernel_nor_the_panel() -> None:
    program = (
        "import sys\n"
        "import xtr_asset.bundle._profiler\n"
        "print(sorted({'xtr_http_kernel', 'xtr_asset.data_collector'} & set(sys.modules)))\n"
    )

    result = subprocess.run(  # noqa: S603 — a fixed program on this interpreter, no untrusted input
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "[]"

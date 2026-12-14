"""The jinja panel's services, through a booted kernel with the http kernel profiling or not."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, override

import jinja2
import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle
from xtr_http_kernel.bundle import HttpKernelBundle, HttpKernelConfig, ProfilerConfig
from xtr_http_kernel.profiler import Profiler
from xtr_stopwatch import Stopwatch

from xtr_jinja.bundle import JinjaBundle, JinjaConfig
from xtr_jinja.data_collector import JinjaDataCollector
from xtr_jinja.profiler import ProfileRecorder, ProfilingTemplate

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@as_bundle("jinja_profiler_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


def _http_kernel(tmp_path: Path, *, profiling: bool) -> type[AnyBundle]:
    """A bundle turning the http kernel's profiler on or off, its profiles kept in ``tmp_path``."""
    profiler = ProfilerConfig(enabled=profiling, storage_path=str(tmp_path))

    @as_bundle("jinja_profiler_http_kernel")
    class Profiling(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(
                HttpKernelConfig, lambda config: replace(config, profiler=profiler)
            )

    return Profiling


def _kernel(*bundles: type[AnyBundle]) -> Kernel:
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_jinja", env="test", bundles=listed, resources=())


def _profiled(tmp_path: Path) -> Kernel:
    return _kernel(HttpKernelBundle, _http_kernel(tmp_path, profiling=True))


async def test_while_requests_are_profiled_the_collector_is_the_jinja_panel(
    tmp_path: Path,
) -> None:
    async with await _profiled(tmp_path).boot() as booted:
        profiler = await booted.container.get(Profiler)

        assert isinstance(profiler.get("jinja"), JinjaDataCollector)


async def test_while_requests_are_profiled_templates_are_loaded_to_be_recorded(
    tmp_path: Path,
) -> None:
    async with await _profiled(tmp_path).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

        assert environment.template_class is ProfilingTemplate


async def test_while_requests_are_profiled_each_template_shows_on_the_request_timeline(
    tmp_path: Path,
) -> None:
    async with await _profiled(tmp_path).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        recorder = await booted.container.get(ProfileRecorder)
        timing = await booted.container.get(Stopwatch)
        _ = recorder.begin()
        timing.open_section()

        _ = await environment.from_string("Hello").render_async()

        assert timing.get_event("<template>").category == "template"


async def test_with_the_profiler_off_nothing_is_profiled(tmp_path: Path) -> None:
    kernel = _kernel(HttpKernelBundle, _http_kernel(tmp_path, profiling=False))

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

        assert not booted.container.has(JinjaDataCollector)
        assert not booted.container.has(ProfileRecorder)
        assert environment.template_class is jinja2.Template


async def test_without_the_http_kernel_nothing_is_profiled() -> None:
    async with await _kernel().boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

        assert not booted.container.has(JinjaDataCollector)
        assert environment.template_class is jinja2.Template

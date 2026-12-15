"""End-to-end: the stopwatch tag times templates on the application's stopwatch, in debug mode."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    NoConfig,
    ServiceConfigurator,
    as_bundle,
)
from xtr_stopwatch import Stopwatch, UnknownEventError

from xtr_jinja.bundle import JinjaBundle, JinjaConfig, _bridges
from xtr_jinja.extension.stopwatch_tag import TEMPLATE_CATEGORY

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

_TIMED = "{% stopwatch 'list' %}items{% endstopwatch %}"


def stopwatch() -> Stopwatch:
    return Stopwatch()


@final
@as_bundle("bridge_stopwatch")
class _StopwatchBundle(Bundle[NoConfig]):
    """Registers a stopwatch, as the profiler and the traced event dispatcher do."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(stopwatch)


@as_bundle("bridge_stopwatch_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


def _kernel(*bundles: type[AnyBundle], debug: bool = True) -> Kernel:
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_jinja", env="test", debug=debug, bundles=listed, resources=())


async def _timed_on_the_application_stopwatch(kernel: Kernel) -> tuple[str, Stopwatch]:
    async with await kernel.boot() as booted:
        timing = await booted.container.get(Stopwatch)
        environment = await booted.container.get(jinja2.Environment)
        timing.open_section()
        return await environment.from_string(_TIMED).render_async(), timing


async def test_in_debug_mode_a_section_is_timed_on_the_application_stopwatch() -> None:
    rendered, timing = await _timed_on_the_application_stopwatch(_kernel(_StopwatchBundle))

    assert rendered == "items"
    assert timing.get_event("list").category == TEMPLATE_CATEGORY


async def test_out_of_debug_mode_nothing_is_timed() -> None:
    rendered, timing = await _timed_on_the_application_stopwatch(
        _kernel(_StopwatchBundle, debug=False)
    )

    assert rendered == "items"
    with pytest.raises(UnknownEventError):
        _ = timing.get_event("list")


async def test_without_a_stopwatch_the_tag_renders_what_it_encloses() -> None:
    async with await _kernel().boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert await environment.from_string(_TIMED).render_async() == "items"


async def test_without_the_stopwatch_package_a_template_using_the_tag_does_not_compile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def nowhere(name: str) -> None:
        del name

    monkeypatch.setattr(_bridges, "find_spec", nowhere)
    async with await _kernel(_StopwatchBundle).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    with pytest.raises(jinja2.TemplateSyntaxError, match="stopwatch"):
        _ = environment.compile(_TIMED)

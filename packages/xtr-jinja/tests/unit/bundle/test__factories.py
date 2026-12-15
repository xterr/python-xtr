from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, get_type_hints

import jinja2
import pytest
from xtr_dependency_injection import ServiceLocator

from xtr_jinja import (
    AppVariable,
    EnvironmentOptions,
    FileExtensionEscapingStrategy,
    FilesystemLoader,
    TemplateRenderer,
)
from xtr_jinja.bundle import JinjaConfig
from xtr_jinja.bundle._factories import (
    environment_options_factory,
    filesystem_loader,
    jinja_environment,
    template_renderer,
)
from xtr_jinja.extension import ExtensionInterface
from xtr_jinja.profiler import ProfilingCodeGenerator, ProfilingTemplate

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_service_contracts import ContainerInterface


@final
class _Deciding:
    def decide(self, name: str | None) -> bool:
        return name is None


def _options(
    config: JinjaConfig,
    *,
    kernel_debug: bool = False,
    cache_dir: str | None = None,
    profiling: bool = False,
) -> EnvironmentOptions:
    return environment_options_factory(None)(
        config,
        kernel_debug=kernel_debug,
        cache_dir=cache_dir,
        profiling=profiling,
        autoescape_service=None,
    )


def test_unset_switches_follow_the_kernel_debug_mode() -> None:
    options = _options(JinjaConfig(), kernel_debug=True)

    assert (options.debug, options.strict_variables, options.auto_reload) == (True, True, True)


def test_unset_switches_follow_debug_when_it_is_set() -> None:
    options = _options(JinjaConfig(debug=False), kernel_debug=True)

    assert (options.debug, options.strict_variables, options.auto_reload) == (False, False, False)


def test_set_switches_are_kept_whatever_debug_says() -> None:
    options = _options(JinjaConfig(debug=False, strict_variables=True, auto_reload=True))

    assert (options.strict_variables, options.auto_reload) == (True, True)


def test_the_configured_settings_are_the_environments() -> None:
    config = JinjaConfig(
        optimized=False,
        trim_blocks=False,
        lstrip_blocks=False,
        keep_trailing_newline=True,
        cache_size=12,
        extensions=("jinja2.ext.do",),
    )

    options = _options(config, cache_dir="/var/cache/jinja")

    assert options.cache_dir == "/var/cache/jinja"
    assert (options.optimized, options.trim_blocks, options.lstrip_blocks) == (False, False, False)
    assert (options.keep_trailing_newline, options.cache_size) == (True, 12)
    assert options.extensions == ("jinja2.ext.do",)
    assert options.enable_async


@pytest.mark.parametrize("profiling", [True, False])
def test_the_options_say_whether_templates_are_profiled(profiling: bool) -> None:
    assert _options(JinjaConfig(), profiling=profiling).profiling is profiling


def test_without_an_autoescape_service_the_file_name_decides() -> None:
    assert _options(JinjaConfig()).autoescape == FileExtensionEscapingStrategy.guess


def test_an_autoescape_service_decides_through_its_method() -> None:
    config = JinjaConfig(autoescape_service=_Deciding, autoescape_service_method="decide")
    service = _Deciding()

    options = environment_options_factory(_Deciding)(
        config, kernel_debug=False, cache_dir=None, profiling=False, autoescape_service=service
    )

    assert options.autoescape == service.decide


def test_the_autoescape_service_is_asked_of_the_container_by_its_class() -> None:
    hints = get_type_hints(environment_options_factory(_Deciding))

    assert hints["autoescape_service"] is _Deciding


def test_the_loader_searches_each_namespace_in_the_order_given() -> None:
    loader = filesystem_loader(
        "/project", {"__main__": ["a", "b"], "fixture": ["c"], "!fixture": ["d"]}
    )

    assert loader.get_namespaces() == ["__main__", "fixture", "!fixture"]
    assert loader.get_paths() == ["a", "b"]
    assert loader.get_paths("fixture") == ["c"]
    assert loader.get_paths("!fixture") == ["d"]


def test_the_loader_resolves_a_relative_directory_against_the_project(tmp_path: Path) -> None:
    (tmp_path / "templates").mkdir()
    _ = (tmp_path / "templates" / "page.html.j2").write_text("page", encoding="utf-8")

    loader = filesystem_loader(str(tmp_path), {FilesystemLoader.MAIN_NAMESPACE: ["templates"]})

    assert loader.exists("page.html.j2")


async def _environment(*, profiling: bool) -> jinja2.Environment:
    """Build the environment from options profiling or not, and no extension."""
    nowhere = cast("ContainerInterface", object())
    return await jinja_environment(
        EnvironmentOptions(profiling=profiling),
        jinja2.DictLoader({}),
        AppVariable("test", debug=False),
        ServiceLocator[ExtensionInterface](nowhere, {}),
        extension_names=[],
        globals_={},
    )


@pytest.mark.anyio
async def test_a_profiling_environment_compiles_and_loads_templates_to_be_recorded() -> None:
    environment = await _environment(profiling=True)

    assert environment.code_generator_class is ProfilingCodeGenerator
    assert environment.template_class is ProfilingTemplate


@pytest.mark.anyio
async def test_an_environment_not_profiling_keeps_the_engine_classes() -> None:
    environment = await _environment(profiling=False)

    assert environment.code_generator_class is jinja2.Environment.code_generator_class
    assert environment.template_class is jinja2.Template


def test_the_renderer_renders_through_the_environment() -> None:
    environment = jinja2.Environment(enable_async=True, autoescape=True)

    assert isinstance(template_renderer(environment), TemplateRenderer)

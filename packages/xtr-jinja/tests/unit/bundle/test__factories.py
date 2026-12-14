from __future__ import annotations

from typing import TYPE_CHECKING, final, get_type_hints

import jinja2

from xtr_jinja import FileExtensionEscapingStrategy, FilesystemLoader, TemplateRenderer
from xtr_jinja.bundle import JinjaConfig
from xtr_jinja.bundle._factories import (
    environment_options_factory,
    filesystem_loader,
    template_renderer,
)

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_jinja import EnvironmentOptions


@final
class _Deciding:
    def decide(self, name: str | None) -> bool:
        return name is None


def _options(
    config: JinjaConfig, *, kernel_debug: bool = False, cache_dir: str | None = None
) -> EnvironmentOptions:
    return environment_options_factory(None)(
        config, kernel_debug=kernel_debug, cache_dir=cache_dir, autoescape_service=None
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


def test_without_an_autoescape_service_the_file_name_decides() -> None:
    assert _options(JinjaConfig()).autoescape == FileExtensionEscapingStrategy.guess


def test_an_autoescape_service_decides_through_its_method() -> None:
    config = JinjaConfig(autoescape_service=_Deciding, autoescape_service_method="decide")
    service = _Deciding()

    options = environment_options_factory(_Deciding)(
        config, kernel_debug=False, cache_dir=None, autoescape_service=service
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


def test_the_renderer_renders_through_the_environment() -> None:
    environment = jinja2.Environment(enable_async=True, autoescape=True)

    assert isinstance(template_renderer(environment), TemplateRenderer)

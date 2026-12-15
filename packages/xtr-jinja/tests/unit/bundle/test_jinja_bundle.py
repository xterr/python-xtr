"""The jinja bundle builds unconfigured, and wires the environment its configuration describes."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    ServiceConfigurator,
    as_bundle,
)
from xtr_dependency_injection.testing import assert_zero_config

from xtr_jinja import (
    AppVariable,
    EnvironmentOptions,
    FilesystemLoader,
    TemplateRenderer,
    TemplateRendererInterface,
)
from xtr_jinja.bundle import EXTENSION_TAG, LOADER_TAG, JinjaBundle, JinjaConfig
from xtr_jinja.exception import JinjaRuntimeError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from jinja2.ext import Extension
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@final
class _NeverEscape:
    def decide(self, name: str | None) -> bool:
        del name
        return False


@final
class _Exclaiming:
    """An extension by its getters alone, subclassing nothing: only a tag makes it one."""

    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"exclaim": self.exclaim}

    def exclaim(self, value: str) -> str:
        return f"{value}!"

    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {}

    def get_tests(self) -> Mapping[str, Callable[..., object]]:
        return {}

    def get_globals(self) -> Mapping[str, object]:
        return {}

    def get_tags(self) -> Sequence[type[Extension]]:
        return ()

    def get_environment_attributes(self) -> Mapping[str, object]:
        return {}


def _kernel(transform: Callable[[JinjaConfig], JinjaConfig], *bundles: type[AnyBundle]) -> Kernel:
    """A kernel of the jinja bundle, configured by ``transform``, beside ``bundles``."""

    @as_bundle("jinja_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(JinjaConfig, transform)

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        Configuring: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_jinja", env="test", bundles=listed, resources=())


def _shipping(path: Path) -> type[AnyBundle]:
    """A bundle named ``shipping`` whose files are in ``path``, wherever its code is."""

    @as_bundle("shipping")
    class ShippingBundle(Bundle):
        @override
        def get_path(self) -> str:
            return str(path)

    return ShippingBundle


def _written(path: Path) -> str:
    """Return ``path`` as a configuration writes it: a percent sign doubled."""
    return str(path).replace("%", "%%")


async def test_it_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(JinjaBundle)


async def test_building_the_environment_writes_nothing() -> None:
    kernel = Kernel("xtr_jinja", env="test", bundles={JinjaBundle: {"all": True}}, resources=())

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        cache_dir = Path(str(booted.container.get_parameter("kernel.cache_dir")))

    assert environment.bytecode_cache is not None
    assert not (cache_dir / "jinja").exists()


async def test_compiled_templates_are_kept_in_the_kernel_cache_directory() -> None:
    kernel = Kernel("xtr_jinja", env="test", bundles={JinjaBundle: {"all": True}}, resources=())

    async with await kernel.boot() as booted:
        options = await booted.container.get(EnvironmentOptions)
        cache_dir = Path(str(booted.container.get_parameter("kernel.cache_dir")))

    assert options.cache_dir == f"{cache_dir}/jinja"


async def test_a_cache_turned_off_keeps_no_compiled_template() -> None:
    async with await _kernel(lambda config: replace(config, cache=False)).boot() as booted:
        options = await booted.container.get(EnvironmentOptions)
        environment = await booted.container.get(jinja2.Environment)

    assert options.cache_dir is None
    assert environment.bytecode_cache is None


async def test_a_cache_directory_is_kept_as_written(tmp_path: Path) -> None:
    directory = tmp_path / "%cache%"
    kernel = _kernel(lambda config: replace(config, cache=_written(directory)))

    async with await kernel.boot() as booted:
        options = await booted.container.get(EnvironmentOptions)

    assert options.cache_dir == str(directory)


async def test_a_bundle_template_is_read_from_the_path_the_kernel_publishes(
    tmp_path: Path,
) -> None:
    # Directory names reading as parameter references: escaped neither too little nor twice.
    shipped = tmp_path / "%shipping%"
    (shipped / "templates").mkdir(parents=True)
    _ = (shipped / "templates" / "label.txt.j2").write_text("shipped", encoding="utf-8")
    default = tmp_path / "%app%"
    kernel = _kernel(
        lambda config: replace(config, cache=False, default_path=_written(default)),
        _shipping(shipped),
    )

    async with await kernel.boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        label = await renderer.render("@shipping/label.txt.j2")
        default_path = booted.container.get_parameter("jinja.default_path")

    assert label == "shipped"
    assert default_path == str(default)


async def test_the_loader_searches_configured_paths_then_overrides_then_the_bundle() -> None:
    package, default = Path("/opt/shipping"), Path("/srv/app/templates")
    kernel = _kernel(
        lambda config: replace(
            config,
            default_path=str(default),
            paths={"layouts": None, "mail": "emails", "vendored": "shipping"},
        ),
        _shipping(package),
    )

    async with await kernel.boot() as booted:
        loader = await booted.container.get(FilesystemLoader)

    assert loader.get_paths() == ["layouts", str(default)]
    assert loader.get_paths("emails") == ["mail"]
    assert loader.get_paths("shipping") == [
        "vendored",
        str(default / "bundles" / "shipping"),
        str(package / "templates"),
    ]
    assert loader.get_paths("!shipping") == [str(package / "templates")]


async def test_another_tagged_loader_is_searched_by_priority() -> None:
    def dict_loader() -> jinja2.DictLoader:
        return jinja2.DictLoader({"page.html.j2": "from the dict loader"})

    @as_bundle("dict_loader")
    class DictLoaderBundle(Bundle):
        @override
        def load_extension(
            self, config: object, services: ServiceConfigurator, builder: ContainerBuilder
        ) -> None:
            _ = services.set(dict_loader).add_tag(LOADER_TAG, priority=10)

    kernel = _kernel(lambda config: replace(config, cache=False), DictLoaderBundle)

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        renderer = await booted.container.get(TemplateRendererInterface)
        page = await renderer.render("page.html.j2")

    assert isinstance(environment.loader, jinja2.ChoiceLoader)
    assert page == "from the dict loader"


async def test_an_extension_a_bundle_tags_in_its_process_hook_reaches_the_environment() -> None:
    @as_bundle("late_extension")
    class LateExtensionBundle(Bundle):
        @override
        def load_extension(
            self, config: object, services: ServiceConfigurator, builder: ContainerBuilder
        ) -> None:
            _ = services.set(_Exclaiming)

        @override
        def process(self, builder: ContainerBuilder) -> None:
            _ = builder.get_definition(_Exclaiming).add_tag(EXTENSION_TAG)

    async with await _kernel(lambda config: config, LateExtensionBundle).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert await environment.from_string("{{ 'hi'|exclaim }}").render_async() == "hi!"


async def test_an_autoescape_service_decides_what_is_escaped() -> None:
    kernel = _kernel(
        lambda config: replace(
            config, autoescape_service=_NeverEscape, autoescape_service_method="decide"
        )
    )

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert await environment.from_string("{{ '<b>' }}").render_async() == "<b>"


async def test_without_an_autoescape_service_a_string_template_is_escaped() -> None:
    kernel = Kernel("xtr_jinja", env="test", bundles={JinjaBundle: {"all": True}}, resources=())

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert await environment.from_string("{{ '<b>' }}").render_async() == "&lt;b&gt;"


async def test_the_configured_globals_and_the_application_reach_every_template() -> None:
    kernel = _kernel(lambda config: replace(config, globals={"site": "Bookshop", "off": "5%%"}))

    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    rendered = await environment.from_string(
        "{{ site }} {{ off }} {{ app.environment }}"
    ).render_async()
    assert rendered == "Bookshop 5% test"


async def test_the_application_variable_describes_the_kernel() -> None:
    kernel = Kernel("xtr_jinja", env="test", bundles={JinjaBundle: {"all": True}}, resources=())

    async with await kernel.boot() as booted:
        app = await booted.container.get(AppVariable)

    assert (app.environment, app.debug) == ("test", True)
    with pytest.raises(JinjaRuntimeError, match="install xtr-security"):
        _ = app.user


async def test_with_security_the_application_variable_reads_the_user() -> None:
    @as_bundle("security")
    class SecurityBundle(Bundle):
        pass

    async with await _kernel(lambda config: config, SecurityBundle).boot() as booted:
        app = await booted.container.get(AppVariable)

    # Authenticating, it reads the user from the unit of work, and none is open here.
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = app.user


async def test_templates_are_rendered_by_the_template_renderer() -> None:
    kernel = Kernel("xtr_jinja", env="test", bundles={JinjaBundle: {"all": True}}, resources=())

    async with await kernel.boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)

    assert isinstance(renderer, TemplateRenderer)

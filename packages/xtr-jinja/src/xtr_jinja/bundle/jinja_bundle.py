"""The xtr-jinja bundle: one async template environment for the whole application.

An application listing :class:`JinjaBundle` gets a ``jinja2.Environment`` rendering every
template asynchronously, and a :class:`~xtr_jinja.TemplateRendererInterface` over it. Every
active bundle's ``templates`` directory is the namespace named after the bundle —
``@<bundle name>/page.html.j2`` — searched after the application's own copy in
``<default_path>/bundles/<bundle name>/``; ``@!<bundle name>/`` reaches the bundle's copy
alone. A name without a namespace is read from the configured ``paths`` and then from
``default_path``.

An extension is any service subclassing :class:`~xtr_jinja.AbstractExtension`, or any class
declaring filters, functions or tests with the decorators; a service tagged ``jinja.loader``
adds a loader. Nothing is read from disk until a template is, and compiled templates are kept
under the kernel's cache directory once the first is compiled.

While the http kernel profiles requests, the environment records every template, block and
macro a profiled request renders, and the profiler shows them in its ``jinja`` panel.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, assert_never, cast, final, override

from xtr_dependency_injection import (
    BUNDLE_PASS_PRIORITY,
    Bundle,
    PassStage,
    as_bundle,
    bundle_active,
)

from xtr_jinja.app_variable import AppVariable
from xtr_jinja.cache_warmer import TemplateCacheWarmer
from xtr_jinja.extension import AbstractExtension
from xtr_jinja.loader import FilesystemLoader
from xtr_jinja.template_iterator import TemplateIterator
from xtr_jinja.template_renderer import TemplateRenderer
from xtr_jinja.template_renderer_interface import TemplateRendererInterface

from ._bridges import process_bridges, register_bridges
from ._factories import (
    chain_loader,
    environment_options_factory,
    filesystem_loader,
    jinja_environment,
    template_renderer,
)
from .attribute_extension_pass import AttributeExtensionPass
from .environment_pass import EXTENSION_TAG, EnvironmentPass
from .jinja_config import JinjaConfig
from .loader_pass import LOADER_TAG, LoaderPass

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection import ContainerBuilder, Definition, ServiceConfigurator

__all__ = ["JinjaBundle"]


@final
@as_bundle("jinja", config=JinjaConfig)
class JinjaBundle(Bundle[JinjaConfig]):
    """Registers the environment, its loader, its options, the ``app`` variable and the renderer."""

    @override
    def build(self, builder: ContainerBuilder) -> None:
        """Find the extensions, and add the passes handing them and the loaders on.

        The passes run after every bundle's ``process`` hook, so an extension or a loader a
        bundle registers there counts like any other.
        """
        builder.register_attribute_for_autoconfiguration(
            AttributeExtensionPass.classes_declaring_callables,
            AttributeExtensionPass.autoconfigure_from_attribute,
        )
        _ = builder.register_for_autoconfiguration(AbstractExtension).add_tag(EXTENSION_TAG)
        for collecting_pass in (AttributeExtensionPass(), EnvironmentPass(), LoaderPass()):
            builder.add_compiler_pass(
                collecting_pass,
                stage=PassStage.BEFORE_OPTIMIZATION,
                priority=BUNDLE_PASS_PRIORITY,
            )

    @override
    def load_extension(
        self,
        config: JinjaConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register the environment as ``config`` describes it.

        Nothing here reads the disk: every directory a template may be in is handed to the
        loader by name, and searched only when a template is looked up.
        """
        if bundle_active(builder, "console"):
            services.load("xtr_jinja.command")
        bag = builder.get_parameter_bag()
        # The configuration was resolved already — ``%%`` became ``%`` — and the container
        # resolves parameters and arguments again: a ``%`` in a path must stay as written.
        builder.set_parameter("jinja.default_path", bag.escape_value(config.default_path))
        _ = (
            services.set(filesystem_loader)
            .set_argument("root_path", "%kernel.project_dir%")
            .set_argument("paths", bag.escape_value(_template_paths(config, builder)))
            .add_tag(LOADER_TAG, priority=0)
        )
        _ = services.set(chain_loader).set_argument("loader_names", [])
        profiling = _register_profiler(services, builder)
        _ = _register_options(config, services, builder).set_argument("profiling", profiling)
        register_bridges(config, services, builder)
        _ = services.set(AppVariable).set_arguments(
            {
                "environment": "%kernel.environment%",
                "debug": "%kernel.debug%",
                "security": bundle_active(builder, "security"),
            }
        )
        _ = services.set(jinja_environment).set_arguments(
            {"extension_names": [], "globals_": bag.escape_value(dict(config.globals))}
        )
        _ = services.set(template_renderer)
        services.alias(TemplateRendererInterface, TemplateRenderer)
        if config.cache is not False:
            _ = services.set(TemplateIterator).set_argument(
                "name_patterns", bag.escape_value(list(config.file_name_pattern))
            )
            _ = services.set(TemplateCacheWarmer).add_tag("kernel.cache_warmer")

    @override
    def process(self, builder: ContainerBuilder) -> None:
        """Add what needs services another bundle registers, once every bundle loaded.

        That is the extensions over them and, while requests are profiled, the recorder, which
        times templates on the stopwatch too when one was registered.
        """
        process_bridges(builder)
        if _profiling(builder):
            from ._profiler import (  # noqa: PLC0415 — imports xtr-http-kernel, optional
                process_profiler,
            )

            process_profiler(builder)


def _profiling(builder: ContainerBuilder) -> bool:
    """Tell whether the http kernel profiles requests, and templates with them."""
    if not bundle_active(builder, "http_kernel"):
        return False
    from xtr_http_kernel.bundle import (  # noqa: PLC0415 — xtr-http-kernel is optional; its bundle being active proves it installed
        profiling_active,
    )

    return profiling_active(builder)


def _register_profiler(services: ServiceConfigurator, builder: ContainerBuilder) -> bool:
    """Register the profiler panel when the http kernel profiles requests, and say whether."""
    if not _profiling(builder):
        return False
    from ._profiler import register_profiler  # noqa: PLC0415 — imports xtr-http-kernel, optional

    register_profiler(services)
    return True


def _register_options(
    config: JinjaConfig, services: ServiceConfigurator, builder: ContainerBuilder
) -> Definition:
    """Register the environment's options, and the service deciding what is escaped, if any.

    Returns:
        The options' definition, for the caller to hand it what it decided.
    """
    options = services.set(environment_options_factory(config.autoescape_service))
    _ = options.set_arguments(
        {"kernel_debug": "%kernel.debug%", "cache_dir": _cache_dir(config, builder)}
    )
    if config.autoescape_service is None:
        _ = options.set_argument("autoescape_service", None)
    else:
        _ = services.set(config.autoescape_service)
    return options


def _cache_dir(config: JinjaConfig, builder: ContainerBuilder) -> object:
    """Return where compiled templates are kept, as an argument: ``None`` to keep none."""
    match config.cache:
        case True:
            return "%kernel.cache_dir%/jinja"
        case False:
            return None
        case str() as directory:
            return builder.get_parameter_bag().escape_value(directory)
        case _:  # pragma: no cover -- exhaustive over bool | str
            # A type added to the cache option without a case fails the type check here.
            assert_never(config.cache)


def _template_paths(config: JinjaConfig, builder: ContainerBuilder) -> dict[str, list[str]]:
    """Return the directories of every namespace, the first searched first.

    The configured paths come first, each under its namespace. Every active bundle's
    namespace is the application's copy of its templates, then the bundle's own; its ``!``
    namespace is the bundle's own alone. A name without a namespace is looked up in the
    un-namespaced configured paths, then in ``default_path``.
    """
    paths: dict[str, list[str]] = {}
    for directory, namespace in config.paths.items():
        main = FilesystemLoader.MAIN_NAMESPACE
        paths.setdefault(main if namespace is None else namespace, []).append(directory)
    overrides = Path(config.default_path) / "bundles"
    for name, bundle_path in _bundle_paths(builder).items():
        templates = str(Path(bundle_path) / "templates")
        paths.setdefault(name, []).extend((str(overrides / name), templates))
        paths.setdefault(f"!{name}", []).append(templates)
    paths.setdefault(FilesystemLoader.MAIN_NAMESPACE, []).append(config.default_path)
    return paths


def _bundle_paths(builder: ContainerBuilder) -> dict[str, str]:
    """Map each active bundle to its directory, as ``kernel.bundles_metadata`` publishes it.

    The kernel stores the paths escaped; they are unescaped here, back to the paths as
    written, so they are escaped once more with the directories handed on beside them.
    """
    metadata = cast(
        "Mapping[str, Mapping[str, str]]",
        builder.get_parameter_bag().unescape_value(
            builder.get_parameter("kernel.bundles_metadata")
        ),
    )
    return {name: bundle["path"] for name, bundle in metadata.items()}

"""What the bundle registers: the environment, what it is built from, and the renderer.

The container reads each factory's annotations at runtime to key the service and to know
what to hand it, so everything they name is imported here, not only while type checking.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

import jinja2
from xtr_dependency_injection import ServiceLocator

from xtr_jinja.app_variable import AppVariable
from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension import ExtensionInterface
from xtr_jinja.file_extension_escaping_strategy import FileExtensionEscapingStrategy
from xtr_jinja.loader import FilesystemLoader
from xtr_jinja.template_renderer import TemplateRenderer

from .jinja_config import JinjaConfig

__all__ = [
    "chain_loader",
    "environment_options_factory",
    "filesystem_loader",
    "jinja_environment",
    "template_renderer",
]


def environment_options_factory(
    autoescape_service_class: type | None,
) -> Callable[..., EnvironmentOptions]:
    """Return the factory of the environment's options, one function per build.

    With ``autoescape_service_class``, the factory is handed that service and escapes through
    its configured method; without, it is handed ``None`` and the template's file name decides.
    """

    def environment_options(
        config: JinjaConfig,
        kernel_debug: bool,
        cache_dir: str | None,
        profiling: bool,
        autoescape_service: object,
    ) -> EnvironmentOptions:
        """Build the options ``config`` describes, its unset switches following debug mode.

        Args:
            config: The bundle's configuration.
            kernel_debug: Whether the kernel runs in debug mode.
            cache_dir: Where compiled templates are kept, already worked out from ``cache``.
            profiling: Whether the http kernel profiles requests, and templates with them.
            autoescape_service: The service deciding what is escaped, or ``None``.
        """
        debug = kernel_debug if config.debug is None else config.debug
        return EnvironmentOptions(
            debug=debug,
            strict_variables=debug if config.strict_variables is None else config.strict_variables,
            auto_reload=debug if config.auto_reload is None else config.auto_reload,
            autoescape=(
                FileExtensionEscapingStrategy.guess
                if autoescape_service is None
                else getattr(autoescape_service, config.autoescape_service_method)
            ),
            cache_dir=cache_dir,
            optimized=config.optimized,
            trim_blocks=config.trim_blocks,
            lstrip_blocks=config.lstrip_blocks,
            keep_trailing_newline=config.keep_trailing_newline,
            cache_size=config.cache_size,
            extensions=config.extensions,
            profiling=profiling,
        )

    if autoescape_service_class is not None:
        environment_options.__annotations__ = {
            **environment_options.__annotations__,
            "autoescape_service": autoescape_service_class,
        }
    return environment_options


def filesystem_loader(root_path: str, paths: Mapping[str, Sequence[str]]) -> FilesystemLoader:
    """Build the loader searching ``paths``, each namespace's directories in order.

    Args:
        root_path: The project directory, which a relative directory is resolved against.
        paths: The directories of each namespace, the first searched first.
    """
    loader = FilesystemLoader(root_path=root_path)
    for namespace, directories in paths.items():
        loader.set_paths(directories, namespace)
    return loader


async def chain_loader(
    loaders: ServiceLocator[jinja2.BaseLoader], loader_names: Sequence[str]
) -> jinja2.ChoiceLoader:
    """Chain the tagged loaders, the first searched first.

    Args:
        loaders: The tagged loaders, built only when the chain is.
        loader_names: Their qualifiers, highest priority first — written by
            :class:`~xtr_jinja.bundle.loader_pass.LoaderPass`.
    """
    return jinja2.ChoiceLoader([await loaders.get(name) for name in loader_names])


async def jinja_environment(  # noqa: PLR0913 — the container hands each in by name
    options: EnvironmentOptions,
    loader: jinja2.BaseLoader,
    app: AppVariable,
    extensions: ServiceLocator[ExtensionInterface],
    *,
    extension_names: Sequence[str],
    globals_: Mapping[str, object],
) -> jinja2.Environment:
    """Build the environment every template is rendered through.

    When ``options`` profile, templates are compiled and loaded to record each template, block
    and macro they render; the profiler extension, among ``extensions``, holds the recorder.

    Args:
        options: How the environment is set up.
        loader: Where templates are read from — written by
            :class:`~xtr_jinja.bundle.loader_pass.LoaderPass`.
        app: The ``app`` variable every template sees.
        extensions: The tagged extensions, built only when the environment is.
        extension_names: Their qualifiers, highest priority first — written by
            :class:`~xtr_jinja.bundle.environment_pass.EnvironmentPass`.
        globals_: The configured variables every template sees; one named ``app`` replaces
            the application variable.
    """
    built = [await extensions.get(name) for name in extension_names]
    variables = {"app": app, **globals_}
    if not options.profiling:
        return create_environment(options, loader, built, variables)
    # Imported here: the profiler records through xtr-http-kernel, which an environment
    # profiling — the http kernel's profiler being on — proves installed.
    from xtr_jinja.profiler import (  # noqa: PLC0415 — needs xtr-http-kernel, optional
        ProfilingCodeGenerator,
        ProfilingTemplate,
    )

    return create_environment(
        options,
        loader,
        built,
        variables,
        code_generator_class=ProfilingCodeGenerator,
        template_class=ProfilingTemplate,
    )


def template_renderer(environment: jinja2.Environment) -> TemplateRenderer:
    """Build the renderer rendering through ``environment``."""
    return TemplateRenderer(environment)

"""The xtr-translation bundle: a translator over the application's translation files.

An application listing :class:`TranslationBundle` gets ``TranslatorInterface``: a translator
reading every active bundle's ``translations`` directory, then the configured ``paths``, then
the application's own ``translations`` directory — a later one's message winning — each file
named ``<domain>.<locale>.<format>``. Nothing is read until the first translation, and each
locale's catalogue is cached once built. The locale translated into follows the request's,
when the http kernel bundle is active. With a console come the commands that lint, debug,
extract and exchange the translations with a provider.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_dependency_injection import Bundle, as_bundle, bundle_active, required_bundle
from xtr_translation_contracts import TranslatorInterface

from xtr_translation.dumper.csv_file_dumper import CsvFileDumper
from xtr_translation.dumper.dumper_interface import DumperInterface
from xtr_translation.dumper.ini_file_dumper import IniFileDumper
from xtr_translation.dumper.json_file_dumper import JsonFileDumper
from xtr_translation.dumper.mo_file_dumper import MoFileDumper
from xtr_translation.dumper.po_file_dumper import PoFileDumper
from xtr_translation.dumper.qt_file_dumper import QtFileDumper
from xtr_translation.dumper.xliff_file_dumper import XliffFileDumper
from xtr_translation.dumper.yaml_file_dumper import YamlFileDumper
from xtr_translation.extractor.chain_extractor import ChainExtractor
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.identity_translator import IdentityTranslator
from xtr_translation.loader.csv_file_loader import CsvFileLoader
from xtr_translation.loader.ini_file_loader import IniFileLoader
from xtr_translation.loader.json_file_loader import JsonFileLoader
from xtr_translation.loader.loader_interface import LoaderInterface
from xtr_translation.loader.mo_file_loader import MoFileLoader
from xtr_translation.loader.po_file_loader import PoFileLoader
from xtr_translation.loader.qt_file_loader import QtFileLoader
from xtr_translation.loader.xliff_file_loader import XliffFileLoader
from xtr_translation.loader.yaml_file_loader import YamlFileLoader
from xtr_translation.provider.null_provider_factory import NullProviderFactory
from xtr_translation.provider.provider_factory_interface import ProviderFactoryInterface
from xtr_translation.provider.translation_provider_collection import (
    TranslationProviderCollection,
)
from xtr_translation.reader.translation_reader import TranslationReader
from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface
from xtr_translation.translator import Translator
from xtr_translation.translator_bag_interface import TranslatorBagInterface
from xtr_translation.writer.translation_writer import TranslationWriter
from xtr_translation.writer.translation_writer_interface import TranslationWriterInterface

from ._factories import (
    TRANSLATION_CHANNEL,
    chain_extractor,
    locale_switcher,
    provider_collection,
    python_ast_extractor,
    translation_reader,
    translation_writer,
    translator,
    translator_interface_factory,
)
from .translation_cache_warmer import TranslationCacheWarmer
from .translation_config import TranslationConfig

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = [
    "DUMPER_TAG",
    "EXTRACTOR_TAG",
    "LOADER_TAG",
    "PROVIDER_FACTORY_TAG",
    "TranslationBundle",
]

LOADER_TAG: Final = "translation.loader"
"""The tag of a loader; its ``alias`` attribute is the file extension it reads."""

DUMPER_TAG: Final = "translation.dumper"
"""The tag of a dumper; its ``alias`` attribute is the format name it writes."""

EXTRACTOR_TAG: Final = "translation.extractor"
"""The tag of a source extractor; its ``alias`` attribute is the name it runs under."""

PROVIDER_FACTORY_TAG: Final = "translation.provider_factory"
"""The tag of a translation provider factory."""

_LOADERS: Final[tuple[tuple[type[LoaderInterface], tuple[str, ...]], ...]] = (
    (JsonFileLoader, ("json",)),
    (CsvFileLoader, ("csv",)),
    (IniFileLoader, ("ini",)),
    (YamlFileLoader, ("yaml", "yml")),
    (PoFileLoader, ("po",)),
    (MoFileLoader, ("mo",)),
    (XliffFileLoader, ("xlf", "xliff")),
    (QtFileLoader, ("ts",)),
)
"""The loaders of every format a translation file can be written in, and its extensions."""

_DUMPERS: Final[tuple[tuple[type[DumperInterface], str], ...]] = (
    (JsonFileDumper, "json"),
    (CsvFileDumper, "csv"),
    (IniFileDumper, "ini"),
    (PoFileDumper, "po"),
    (MoFileDumper, "mo"),
    (XliffFileDumper, "xlf"),
    (QtFileDumper, "ts"),
)
"""The dumpers writing a format under its own name; YAML is registered apart."""

_UNIT_PARTICIPANT_TAG: Final = "kernel.unit_participant"


@final
@required_bundle("xtr_http_kernel.bundle:HttpKernelBundle", ignore_on_invalid=True)
@required_bundle("xtr_logging.bundle:LoggingBundle", ignore_on_invalid=True)
@required_bundle("xtr_console.bundle:ConsoleBundle", ignore_on_invalid=True)
@as_bundle("translation", config=TranslationConfig)
class TranslationBundle(Bundle[TranslationConfig]):
    """Registers the translator, its formats, the locale switcher and the commands."""

    def __init__(self) -> None:
        """Start with the default configuration, until :meth:`load_extension` reads the real one."""
        self._config = TranslationConfig()

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        """Declare the ``translation`` logging channel, when logging is active."""
        if bundle_active(builder, "logging"):
            builder.prepend_extension_config("logging", _add_translation_channel)

    @override
    def load_extension(
        self,
        config: TranslationConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register the translator from ``config``, or one returning messages as written.

        Nothing here reads the disk: the translation directories are handed to the
        translator by name, and scanned the first time it translates.
        """
        self._config = config
        if not config.enabled:
            _ = services.set(_identity_translator)
            return
        locale = _default_locale(builder)
        _ = (
            services.set(translator)
            .set_argument("locale", locale)
            .set_argument("debug", "%kernel.debug%")
            .set_argument("fallbacks", config.fallbacks)
            .set_argument("cache_dir", _escaped(builder, config.cache_dir))
            .set_argument(
                "resource_directories", _escaped(builder, _resource_directories(builder, config))
            )
            .set_argument("global_parameters", _escaped(builder, tuple(config.globals.items())))
            .add_tag(_UNIT_PARTICIPANT_TAG)
        )
        profiled = _profiled(builder)
        if profiled:
            from ._profiler import register_profiler  # noqa: PLC0415 — needs xtr-http-kernel

            register_profiler(services)
        _ = services.set(
            translator_interface_factory(
                config.pseudo_localization,
                logged=config.logging and bundle_active(builder, "logging"),
                profiled=profiled,
            )
        )
        services.alias(TranslatorBagInterface, Translator)
        _ = (
            services.set(locale_switcher)
            .set_argument("default_locale", locale)
            .add_tag(_UNIT_PARTICIPANT_TAG)
        )
        _ = (
            services.set(TranslationCacheWarmer)
            .set_argument("cache_dir", _escaped(builder, config.cache_dir))
            .add_tag("kernel.cache_warmer")
        )
        _register_formats(services)
        _ = (
            services.set(provider_collection)
            .set_argument(
                "providers",
                _escaped(
                    builder,
                    tuple(
                        (name, provider.dsn, provider.domains, provider.locales)
                        for name, provider in config.providers.items()
                    ),
                ),
            )
            .set_argument("enabled_locales", _enabled_locales(builder))
        )
        if bundle_active(builder, "console"):
            services.load("xtr_translation.command")

    @override
    def process(self, builder: ContainerBuilder) -> None:
        """Hand every tagged format, extractor and provider factory to the services using them.

        Runs after every bundle loaded, so a format an application or another bundle tagged
        is read like the bundle's own. With a console, the commands get the directories they
        search and write.
        """
        if not self._config.enabled:
            return
        loaders = _alias_tagged(builder, LOADER_TAG, LoaderInterface)
        _ = builder.get_definition(Translator).set_argument("loader_formats", loaders)
        _ = builder.get_definition(TranslationReader).set_argument("loader_formats", loaders)
        _ = builder.get_definition(TranslationWriter).set_argument(
            "dumper_formats", _alias_tagged(builder, DUMPER_TAG, DumperInterface)
        )
        _ = builder.get_definition(ChainExtractor).set_argument(
            "extractor_formats", _alias_tagged(builder, EXTRACTOR_TAG, ExtractorInterface)
        )
        _ = builder.get_definition(TranslationProviderCollection).set_argument(
            "factory_names",
            _alias_tagged(builder, PROVIDER_FACTORY_TAG, ProviderFactoryInterface),
        )
        if bundle_active(builder, "console"):
            _configure_commands(builder, self._config)


def _register_formats(services: ServiceConfigurator) -> None:
    """Register every loader, dumper and extractor, tagged, and the services collecting them."""
    for loader, extensions in _LOADERS:
        definition = services.set(loader)
        for extension in extensions:
            _ = definition.add_tag(LOADER_TAG, alias=extension)
    for dumper, name in _DUMPERS:
        _ = services.set(dumper).add_tag(DUMPER_TAG, alias=name)
    for extension in ("yml", "yaml"):
        _ = (
            services.set(YamlFileDumper, qualifier=extension)
            .set_argument("extension", extension)
            .add_tag(DUMPER_TAG, alias=extension)
        )
    _ = services.set(python_ast_extractor).add_tag(EXTRACTOR_TAG, alias="python")
    _ = services.set(NullProviderFactory).add_tag(PROVIDER_FACTORY_TAG)
    _ = services.set(translation_reader)
    services.alias(TranslationReaderInterface, TranslationReader)
    _ = services.set(translation_writer)
    services.alias(TranslationWriterInterface, TranslationWriter)
    _ = services.set(chain_extractor)
    services.alias(ExtractorInterface, ChainExtractor)


def _alias_tagged(builder: ContainerBuilder, tag: str, interface: type) -> tuple[str, ...]:
    """Alias every service tagged ``tag`` under ``interface``, and return the names, in order.

    A service is aliased under its tag's ``alias`` attribute, else under ``<tag>.<index>``. A
    later service under a name another already has takes it over, as a later registration
    does, so an application replaces a format by tagging its own loader with its extension.
    """
    names: dict[str, None] = {}
    for (service, qualifier), attribute_list in builder.find_tagged_service_ids(tag).items():
        for attributes in attribute_list:
            alias = attributes.get("alias")
            name = alias if isinstance(alias, str) and alias else f"{tag}.{len(names)}"
            builder.set_alias(interface, service, alias_qualifier=name, target_qualifier=qualifier)
            names[name] = None
    return tuple(names)


def _profiled(builder: ContainerBuilder) -> bool:
    """Tell whether the http kernel profiles requests, so the panel records translations."""
    if not bundle_active(builder, "http_kernel"):
        return False
    # xtr-http-kernel is optional; its bundle being active proves it installed.
    from xtr_http_kernel.bundle import profiling_active  # noqa: PLC0415 — optional peer

    return profiling_active(builder)


def _default_locale(builder: ContainerBuilder) -> str:
    """Return the locale translated into: the request locale's default, else ``en``."""
    return "%http_kernel.default_locale%" if bundle_active(builder, "http_kernel") else "en"


def _enabled_locales(builder: ContainerBuilder) -> object:
    """Return the locales an application has: the request locale's, else every one."""
    return "%http_kernel.enabled_locales%" if bundle_active(builder, "http_kernel") else ()


def _bundle_directories(builder: ContainerBuilder) -> dict[str, str]:
    """Map each active bundle to the directory of the package it ships in.

    The packages are already imported — the bundles were — so this only reads where they
    are; nothing on disk is looked at.
    """
    bundles = cast("Mapping[str, str]", builder.get_parameter("kernel.bundles"))
    directories: dict[str, str] = {}
    for name, qualified in bundles.items():
        package = sys.modules.get(qualified.partition(":")[0].split(".")[0])
        location = getattr(package, "__file__", None)
        if isinstance(location, str):
            directories[name] = str(Path(location).parent)
    return directories


def _resource_directories(builder: ContainerBuilder, config: TranslationConfig) -> tuple[str, ...]:
    """Return the translation directories, the first read first and the last winning."""
    bundled = tuple(
        str(Path(directory) / "translations") for directory in _bundle_directories(builder).values()
    )
    return (*bundled, *config.paths, config.default_path)


def _configure_commands(builder: ContainerBuilder, config: TranslationConfig) -> None:
    """Give each command the locales and directories it works on."""
    # Imported only with a console, so an application without one never loads xtr-console.
    from xtr_translation.command import (  # noqa: PLC0415 — optional: only with a console
        TranslationDebugCommand,
        TranslationExtractCommand,
        TranslationLintCommand,
        TranslationPullCommand,
        TranslationPushCommand,
        XliffUpdateSourcesCommand,
    )

    locale = _default_locale(builder)
    enabled = _enabled_locales(builder)
    bundles = _bundle_directories(builder)
    written = _escaped(builder, (*config.paths, config.default_path))
    searched = cast(
        "Mapping[str, object]",
        _escaped(
            builder,
            {
                "default_translations_path": config.default_path,
                "translations_paths": config.paths,
                "code_paths": config.code_paths,
                "bundle_directories": bundles,
            },
        ),
    )
    _ = builder.get_definition(TranslationDebugCommand).set_arguments(searched)
    _ = (
        builder.get_definition(TranslationExtractCommand)
        .set_arguments(searched)
        .set_argument("default_locale", locale)
    )
    _ = builder.get_definition(TranslationLintCommand).set_argument("enabled_locales", enabled)
    for command in (TranslationPullCommand, XliffUpdateSourcesCommand):
        _ = (
            builder.get_definition(command)
            .set_argument("default_locale", locale)
            .set_argument("translation_paths", written)
            .set_argument("enabled_locales", enabled)
        )
    _ = (
        builder.get_definition(TranslationPushCommand)
        .set_argument("translation_paths", written)
        .set_argument("enabled_locales", enabled)
    )


def _escaped(builder: ContainerBuilder, value: object) -> object:
    """Return ``value`` with its percent signs doubled, so arguments hand it over as written.

    The configuration's strings were resolved already — ``%%`` became ``%`` — and the
    container resolves an argument's strings again: a message's ``%name%`` placeholder, or a
    ``%`` in a path, must not be read as a parameter a second time.
    """
    return builder.get_parameter_bag().escape_value(value)


def _identity_translator() -> TranslatorInterface:
    """Translate nothing: each message comes back as written, its parameters filled in."""
    return IdentityTranslator()


def _add_translation_channel(config: object) -> object:
    """Declare the ``translation`` channel through the logging config's own ``with_channels``.

    Duck-typed: this package depends on the logging contracts only, never on xtr-logging,
    so it asks the config it is handed rather than importing its type.
    """
    with_channels = cast("Callable[[str], object] | None", getattr(config, "with_channels", None))
    return with_channels(TRANSLATION_CHANNEL) if with_channels is not None else config

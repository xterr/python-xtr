"""The factories the translation bundle builds its services with.

Their parameters are read by the container at runtime, so every annotation they carry stays a
runtime import. The loaders, dumpers, extractors and provider factories reach them through a
locator, by the names the bundle's ``process`` hook aliased them under, so nothing is built
before the service needing them is.
"""

from __future__ import annotations

# Read at runtime: the container fills factory parameters from annotations.
from collections.abc import Awaitable, Callable
from typing import Annotated

from xtr_dependency_injection import ServiceLocator, Target, named_factory
from xtr_dependency_injection.integration import register_detached_variable
from xtr_logging_contracts import LoggerInterface
from xtr_translation_contracts import TranslatorInterface

from xtr_translation.data_collector_translator import DataCollectorTranslator
from xtr_translation.dumper.dumper_interface import DumperInterface
from xtr_translation.extractor.chain_extractor import ChainExtractor
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.extractor.python_ast_extractor import PythonAstExtractor
from xtr_translation.extractor.visitor.trans_method_visitor import TransMethodVisitor
from xtr_translation.extractor.visitor.translatable_message_visitor import (
    TranslatableMessageVisitor,
)
from xtr_translation.loader.loader_interface import LoaderInterface
from xtr_translation.locale_switcher import LocaleSwitcher
from xtr_translation.logging_translator import LoggingTranslator
from xtr_translation.provider.provider_factory_interface import ProviderFactoryInterface
from xtr_translation.provider.translation_provider_collection import (
    TranslationProviderCollection,
)
from xtr_translation.provider.translation_provider_collection_factory import (
    TranslationProviderCollectionFactory,
)
from xtr_translation.provider.translation_provider_config import TranslationProviderConfig
from xtr_translation.pseudo_localization_translator import PseudoLocalizationTranslator
from xtr_translation.reader.translation_reader import TranslationReader
from xtr_translation.translatable_message import TranslatableMessage
from xtr_translation.translator import Translator
from xtr_translation.writer.translation_writer import TranslationWriter

from .global_parameter_config import GlobalParameterConfig
from .pseudo_localization_config import PseudoLocalizationConfig

__all__ = [
    "TRANSLATION_CHANNEL",
    "chain_extractor",
    "locale_switcher",
    "provider_collection",
    "python_ast_extractor",
    "translation_reader",
    "translation_writer",
    "translator",
    "translator_interface_factory",
]

TRANSLATION_CHANNEL = "translation"
"""The logging channel a missing message is logged on."""


async def translator(  # noqa: PLR0913 — one argument per setting the bundle hands over.
    loaders: ServiceLocator[LoaderInterface],
    *,
    locale: str,
    debug: bool,
    loader_formats: tuple[str, ...] = (),
    fallbacks: tuple[str, ...] = (),
    cache_dir: str | None = None,
    resource_directories: tuple[str, ...] = (),
    global_parameters: tuple[tuple[str, str | GlobalParameterConfig], ...] = (),
) -> Translator:
    """Build the translator, reading the files of ``resource_directories`` once first asked.

    Nothing is read or written here: the directories are scanned and the catalogues built
    the first time a translation is asked for.
    """
    built = Translator(
        locale,
        cache_dir=cache_dir,
        debug=debug,
        resource_directories=[(directory, loader_formats) for directory in resource_directories],
    )
    # Set rather than handed over: the fallbacks then vary the cache, and are reported.
    built.set_fallback_locales(fallbacks or (locale,))
    # A new connection starts in the default locale, whatever the request it was copied from.
    register_detached_variable(*built.detached_variable)
    for name in loader_formats:
        built.add_loader(name, await loaders.get(name))
    for name, parameter in global_parameters:
        if isinstance(parameter, str):
            built.add_global_parameter(name, parameter)
        elif parameter.message is not None:
            built.add_global_parameter(
                name,
                TranslatableMessage(parameter.message, parameter.parameters, parameter.domain),
            )
        else:
            built.add_global_parameter(name, str(parameter.value))
    return built


def translator_interface_factory(
    pseudo_localization: PseudoLocalizationConfig, *, logged: bool, profiled: bool = False
) -> Callable[..., Awaitable[TranslatorInterface]]:
    """Return the factory of the translator the application asks for.

    It is the translator itself, wrapped: in the profiler's recording translator when
    ``profiled``, in a logger of missing messages when ``logged``, then in pseudo-localization
    when that is enabled.
    """

    async def translator_interface(
        translator: Translator,
        logger: LoggerInterface | None = None,
        collected: DataCollectorTranslator | None = None,
    ) -> TranslatorInterface:
        inner = translator if collected is None else collected
        wrapped: TranslatorInterface = inner
        if logger is not None:
            wrapped = LoggingTranslator(inner, logger)
        if pseudo_localization.enabled:
            wrapped = PseudoLocalizationTranslator(
                wrapped,
                accents=pseudo_localization.accents,
                expansion_factor=pseudo_localization.expansion_factor,
                brackets=pseudo_localization.brackets,
                parse_html=pseudo_localization.parse_html,
                localizable_html_attributes=pseudo_localization.localizable_html_attributes,
            )
        return wrapped

    annotations: dict[str, object] = {"translator": Translator, "return": TranslatorInterface}
    if logged:
        annotations["logger"] = Annotated[LoggerInterface, Target(TRANSLATION_CHANNEL)]
    if profiled:
        annotations["collected"] = DataCollectorTranslator
    translator_interface.__annotations__ = annotations
    return named_factory(translator_interface, "translator_interface")


def locale_switcher(translator: Translator, default_locale: str) -> LocaleSwitcher:
    """Build the locale switcher, passing every switch on to the translator."""
    switcher = LocaleSwitcher(default_locale, [translator])
    # A new connection starts in the default locale, whatever the request it was copied from.
    register_detached_variable(*switcher.detached_variable)
    return switcher


async def translation_reader(
    loaders: ServiceLocator[LoaderInterface], loader_formats: tuple[str, ...] = ()
) -> TranslationReader:
    """Build the reader, with a loader for each format."""
    reader = TranslationReader()
    for name in loader_formats:
        reader.add_loader(name, await loaders.get(name))
    return reader


async def translation_writer(
    dumpers: ServiceLocator[DumperInterface], dumper_formats: tuple[str, ...] = ()
) -> TranslationWriter:
    """Build the writer, with a dumper for each format."""
    writer = TranslationWriter()
    for name in dumper_formats:
        writer.add_dumper(name, await dumpers.get(name))
    return writer


async def chain_extractor(
    extractors: ServiceLocator[ExtractorInterface], extractor_formats: tuple[str, ...] = ()
) -> ChainExtractor:
    """Build the extractor running every extractor tagged."""
    chain = ChainExtractor()
    for name in extractor_formats:
        chain.add_extractor(name, await extractors.get(name))
    return chain


def python_ast_extractor() -> PythonAstExtractor:
    """Build the extractor finding messages in Python source."""
    return PythonAstExtractor([TransMethodVisitor(), TranslatableMessageVisitor()])


async def provider_collection(
    factories: ServiceLocator[ProviderFactoryInterface],
    factory_names: tuple[str, ...] = (),
    providers: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...]], ...] = (),
    enabled_locales: tuple[str, ...] = (),
) -> TranslationProviderCollection:
    """Build every configured provider, each by the first factory serving its scheme."""
    built = TranslationProviderCollectionFactory(
        [await factories.get(name) for name in factory_names], enabled_locales
    )
    config: dict[str, TranslationProviderConfig] = {
        name: {"dsn": dsn, "domains": domains, "locales": locales}
        for name, dsn, domains, locales in providers
    }
    return built.from_config(config)

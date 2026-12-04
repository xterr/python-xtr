"""Messages translated from catalogues, falling back through related locales.

An application keeps its texts out of its code: each message has an id, each locale a catalogue
of what the id reads as there, and the code asks a translator for the id in the locale at hand.
When the catalogue lacks the id, the translator looks in related locales before settling for the
id itself.
"""

from __future__ import annotations

from .assert_valid_locale import assert_valid_locale
from .catalogue import (
    AbstractOperation,
    Batch,
    MergeOperation,
    OperationInterface,
    TargetOperation,
)
from .catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from .data_collector_translator import DataCollectorTranslator
from .dumper import (
    CsvFileDumper,
    DumperInterface,
    FileDumper,
    IniFileDumper,
    JsonFileDumper,
    MoFileDumper,
    PoFileDumper,
    QtFileDumper,
    XliffFileDumper,
    YamlFileDumper,
)
from .extractor import (
    AbstractFileExtractor,
    ChainExtractor,
    ExtractorInterface,
    PythonAstExtractor,
)
from .formatter import (
    IntlFormatter,
    IntlFormatterInterface,
    MessageFormatter,
    MessageFormatterInterface,
)
from .identity_translator import IdentityTranslator
from .loader import (
    ArrayLoader,
    CsvFileLoader,
    FileLoader,
    IniFileLoader,
    JsonFileLoader,
    LoaderInterface,
    MoFileLoader,
    PoFileLoader,
    QtFileLoader,
    XliffFileLoader,
    YamlFileLoader,
)
from .locale_fallback_provider import LocaleFallbackProvider
from .locale_switcher import LocaleSwitcher
from .logging_translator import LoggingTranslator
from .message_catalogue import MessageCatalogue
from .message_catalogue_interface import INTL_DOMAIN_SUFFIX, MessageCatalogueInterface
from .metadata_aware_interface import MetadataAwareInterface
from .pseudo_localization_translator import PseudoLocalizationTranslator
from .reader import TranslationReader, TranslationReaderInterface
from .static_message import StaticMessage
from .t import t
from .translatable_message import TranslatableMessage
from .translator import Translator
from .translator_bag import TranslatorBag
from .translator_bag_interface import TranslatorBagInterface
from .writer import TranslationWriter, TranslationWriterInterface

__all__ = [
    "INTL_DOMAIN_SUFFIX",
    "AbstractFileExtractor",
    "AbstractOperation",
    "ArrayLoader",
    "Batch",
    "CatalogueMetadataAwareInterface",
    "ChainExtractor",
    "CsvFileDumper",
    "CsvFileLoader",
    "DataCollectorTranslator",
    "DumperInterface",
    "ExtractorInterface",
    "FileDumper",
    "FileLoader",
    "IdentityTranslator",
    "IniFileDumper",
    "IniFileLoader",
    "IntlFormatter",
    "IntlFormatterInterface",
    "JsonFileDumper",
    "JsonFileLoader",
    "LoaderInterface",
    "LocaleFallbackProvider",
    "LocaleSwitcher",
    "LoggingTranslator",
    "MergeOperation",
    "MessageCatalogue",
    "MessageCatalogueInterface",
    "MessageFormatter",
    "MessageFormatterInterface",
    "MetadataAwareInterface",
    "MoFileDumper",
    "MoFileLoader",
    "OperationInterface",
    "PoFileDumper",
    "PoFileLoader",
    "PseudoLocalizationTranslator",
    "PythonAstExtractor",
    "QtFileDumper",
    "QtFileLoader",
    "StaticMessage",
    "TargetOperation",
    "TranslatableMessage",
    "TranslationReader",
    "TranslationReaderInterface",
    "TranslationWriter",
    "TranslationWriterInterface",
    "Translator",
    "TranslatorBag",
    "TranslatorBagInterface",
    "XliffFileDumper",
    "XliffFileLoader",
    "YamlFileDumper",
    "YamlFileLoader",
    "assert_valid_locale",
    "t",
]

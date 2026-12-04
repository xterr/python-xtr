"""Pulling translations from a translation service and pushing them back.

A provider reaches one service; its factory builds it from a DSN such as
``service://key@default?project=docs``. The application configures its providers by name,
and :class:`TranslationProviderCollectionFactory` builds them all through the factories
installed. Only :class:`NullProvider` ships here; a service's own provider ships in a package
of its own, with a factory tested against :mod:`xtr_translation.testing`.
"""

from __future__ import annotations

from .abstract_provider_factory import AbstractProviderFactory
from .dsn import Dsn
from .filtering_provider import FilteringProvider
from .null_provider import NullProvider
from .null_provider_factory import NullProviderFactory
from .provider_factory_interface import ProviderFactoryInterface
from .provider_interface import ProviderInterface
from .translation_provider_collection import TranslationProviderCollection
from .translation_provider_collection_factory import TranslationProviderCollectionFactory
from .translation_provider_config import TranslationProviderConfig

__all__ = [
    "AbstractProviderFactory",
    "Dsn",
    "FilteringProvider",
    "NullProvider",
    "NullProviderFactory",
    "ProviderFactoryInterface",
    "ProviderInterface",
    "TranslationProviderCollection",
    "TranslationProviderCollectionFactory",
    "TranslationProviderConfig",
]

"""The bundle putting a translator, its formats and its commands under the container.

The library works without it: every class here can be built by hand. The bundle is the
integration — it finds the translation files of every active bundle and of the application,
and follows the request's locale when the http kernel bundle is active.
"""

from __future__ import annotations

from .global_parameter_config import GlobalParameterConfig
from .provider_config import ProviderConfig
from .pseudo_localization_config import PseudoLocalizationConfig
from .translation_bundle import (
    DUMPER_TAG,
    EXTRACTOR_TAG,
    LOADER_TAG,
    PROVIDER_FACTORY_TAG,
    TranslationBundle,
)
from .translation_cache_warmer import TranslationCacheWarmer
from .translation_config import TranslationConfig

__all__ = [
    "DUMPER_TAG",
    "EXTRACTOR_TAG",
    "LOADER_TAG",
    "PROVIDER_FACTORY_TAG",
    "GlobalParameterConfig",
    "ProviderConfig",
    "PseudoLocalizationConfig",
    "TranslationBundle",
    "TranslationCacheWarmer",
    "TranslationConfig",
]

"""The translation profiler panel, registered while the http kernel profiles requests.

Imported only once the http kernel's bundle is active with its profiler on, which proves
xtr-http-kernel installed.
"""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import ServiceConfigurator
from xtr_http_kernel.data_collector import DATA_COLLECTOR_TAG

from xtr_translation.data_collector import TranslationDataCollector
from xtr_translation.data_collector_translator import DataCollectorTranslator
from xtr_translation.translator import Translator

__all__ = ["data_collector_translator", "register_profiler", "translation_data_collector"]

_NAME: Final = "translation"
_TEMPLATE: Final = "@xtr_translation/collector/translation.html.j2"
_PRIORITY: Final = 275


def register_profiler(services: ServiceConfigurator) -> None:
    """Register the collector, and the translator recording every message into it."""
    _ = services.set(translation_data_collector).add_tag(
        DATA_COLLECTOR_TAG, name=_NAME, template=_TEMPLATE, priority=_PRIORITY
    )
    _ = services.set(data_collector_translator)


def translation_data_collector(translator: Translator) -> TranslationDataCollector:
    """Build the collector reporting ``translator``'s locale and settings."""
    return TranslationDataCollector(translator)


def data_collector_translator(
    translator: Translator, collector: TranslationDataCollector
) -> DataCollectorTranslator:
    """Build the translator recording every message into the profiled request's trace."""
    return DataCollectorTranslator(translator, on_collect=collector.record)

"""Romanian by default, French enabled, translations read in memory."""

from __future__ import annotations

from tests.fixtures.app_translation.config import TRANSLATIONS
from xtr_dependency_injection import configure
from xtr_http_kernel.bundle import HttpKernelConfig

from xtr_translation.bundle import TranslationConfig


@configure
def http_kernel() -> HttpKernelConfig:
    return HttpKernelConfig(default_locale="ro", enabled_locales=("ro", "fr"))


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(default_path=str(TRANSLATIONS), cache_dir=None)

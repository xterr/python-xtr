"""A fixture application serving requests in English or French, as each request asks."""

from __future__ import annotations

from tests.fixtures.app_translation.config import TRANSLATIONS
from xtr_dependency_injection import configure
from xtr_http_kernel.bundle import HttpKernelConfig

from xtr_translation.bundle import TranslationConfig


@configure
def http_kernel() -> HttpKernelConfig:
    return HttpKernelConfig(
        default_locale="en",
        enabled_locales=("en", "fr"),
        set_locale_from_accept_language=True,
        set_content_language_from_locale=True,
    )


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(
        default_path=str(TRANSLATIONS), cache_dir=None, globals={"%%site%%": "Bookshop"}
    )

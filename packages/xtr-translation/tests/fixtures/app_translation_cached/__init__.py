"""A fixture application caching its catalogues where the test says, globals and all."""

from __future__ import annotations

import os

from tests.fixtures.app_translation.config import TRANSLATIONS
from xtr_dependency_injection import configure

from xtr_translation.bundle import GlobalParameterConfig, ProviderConfig, TranslationConfig

CACHE_DIR_VARIABLE = "XTR_TRANSLATION_TEST_CACHE_DIR"


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(
        default_path=str(TRANSLATIONS),
        cache_dir=os.environ.get(CACHE_DIR_VARIABLE),
        logging=True,
        providers={"null": ProviderConfig(dsn="null://null")},
        globals={
            "%%site%%": GlobalParameterConfig(message="goodbye"),
            "%%name%%": GlobalParameterConfig(value=42),
        },
    )

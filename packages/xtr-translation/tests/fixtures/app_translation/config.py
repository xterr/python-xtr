"""The application's own translations directory, read in memory, with a global parameter."""

from __future__ import annotations

from pathlib import Path

from xtr_dependency_injection import configure

from xtr_translation.bundle import TranslationConfig

TRANSLATIONS = Path(__file__).parent / "translations"


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(
        default_path=str(TRANSLATIONS),
        cache_dir=None,
        fallbacks=("en",),
        code_paths=(str(Path(__file__).parent),),
        # Doubled: a configuration string names a container parameter between percent signs.
        globals={"%%site%%": "Bookshop"},
    )

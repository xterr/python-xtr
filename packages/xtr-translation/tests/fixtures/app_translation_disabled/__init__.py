"""A fixture application that turns translation off."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_translation.bundle import TranslationConfig


@configure
def translation() -> TranslationConfig:
    return TranslationConfig(enabled=False)

"""Building every locale's catalogue ahead of its first translation."""

from __future__ import annotations

# Read at runtime: the container builds the warmer from its constructor's annotations.
from pathlib import Path
from typing import final, override

from xtr_dependency_injection import CacheWarmerInterface

from xtr_translation.translator import Translator

__all__ = ["TranslationCacheWarmer"]


@final
class TranslationCacheWarmer(CacheWarmerInterface):
    """Builds and caches the catalogue of every locale the translation files hold.

    Optional: a catalogue is also built the first time its locale is asked for, so skipping
    this costs a slower first translation, never a wrong one. ``cache:warmup`` runs it.
    """

    __slots__ = ("_cache_dir", "_translator")

    def __init__(self, translator: Translator, cache_dir: str | None = None) -> None:
        """Warm ``translator``'s catalogues into ``cache_dir``, its own cache directory."""
        self._translator = translator
        self._cache_dir = cache_dir

    @override
    async def warm_up(self, cache_dir: Path, build_dir: Path | None = None) -> None:
        """Cache every locale's catalogue, unless the translator keeps none."""
        del cache_dir, build_dir
        if self._cache_dir is not None:
            _ = self._translator.warm_up(self._cache_dir)

    @override
    def is_optional(self) -> bool:
        """Tell that the catalogues can be built on first use instead."""
        return True

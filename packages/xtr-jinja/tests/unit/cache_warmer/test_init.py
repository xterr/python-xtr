from __future__ import annotations

from xtr_jinja import cache_warmer
from xtr_jinja.cache_warmer.template_cache_warmer import TemplateCacheWarmer


def test_every_exported_name_resolves() -> None:
    assert [name for name in cache_warmer.__all__ if not hasattr(cache_warmer, name)] == []


def test_it_exports_the_template_cache_warmer() -> None:
    assert cache_warmer.TemplateCacheWarmer is TemplateCacheWarmer

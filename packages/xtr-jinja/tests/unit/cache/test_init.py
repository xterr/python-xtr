from __future__ import annotations

from xtr_jinja import cache


def test_every_exported_name_resolves() -> None:
    assert [name for name in cache.__all__ if not hasattr(cache, name)] == []


def test_it_exports_the_cache_and_its_salt() -> None:
    assert sorted(cache.__all__) == ["SaltedFileSystemBytecodeCache", "environment_salt"]

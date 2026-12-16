from __future__ import annotations

from xtr_gotenberg import asset


def test_every_exported_name_resolves() -> None:
    assert [name for name in asset.__all__ if not hasattr(asset, name)] == []


def test_it_exports_where_assets_are_found() -> None:
    assert asset.__all__ == ["AssetBaseDirFormatter"]

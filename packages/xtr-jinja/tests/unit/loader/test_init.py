from __future__ import annotations

from xtr_jinja import loader
from xtr_jinja.loader.filesystem_loader import FilesystemLoader


def test_every_exported_name_resolves() -> None:
    assert [name for name in loader.__all__ if not hasattr(loader, name)] == []


def test_it_exports_the_filesystem_loader() -> None:
    assert loader.FilesystemLoader is FilesystemLoader

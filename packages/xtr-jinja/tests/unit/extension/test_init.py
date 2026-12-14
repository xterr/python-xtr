from __future__ import annotations

from xtr_jinja import extension


def test_every_exported_name_resolves() -> None:
    assert [name for name in extension.__all__ if not hasattr(extension, name)] == []


def test_it_exports_the_extension_model() -> None:
    assert sorted(extension.__all__) == [
        "AbstractExtension",
        "AttributeExtension",
        "ExtensionInterface",
    ]

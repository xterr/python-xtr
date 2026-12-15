from __future__ import annotations

from xtr_jinja import bundle


def test_every_exported_name_resolves() -> None:
    assert [name for name in bundle.__all__ if not hasattr(bundle, name)] == []


def test_it_exports_the_bundle_its_configuration_passes_and_tags() -> None:
    assert sorted(bundle.__all__) == [
        "ATTRIBUTE_EXTENSION_TAG",
        "AttributeExtensionPass",
        "EXTENSION_TAG",
        "EnvironmentPass",
        "JinjaBundle",
        "JinjaConfig",
        "LOADER_TAG",
        "LoaderPass",
    ]

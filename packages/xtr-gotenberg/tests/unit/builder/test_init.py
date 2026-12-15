from __future__ import annotations

from xtr_gotenberg import builder


def test_every_exported_name_resolves() -> None:
    assert [name for name in builder.__all__ if not hasattr(builder, name)] == []


def test_it_exports_what_every_builder_is_made_of() -> None:
    assert sorted(builder.__all__) == [
        "AbstractBuilder",
        "AbstractFileBuilder",
        "BodyBag",
        "BuilderInterface",
        "ConfigurationNode",
        "HeadersBag",
        "Payload",
    ]

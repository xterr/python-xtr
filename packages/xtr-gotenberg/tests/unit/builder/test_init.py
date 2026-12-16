from __future__ import annotations

from xtr_gotenberg import builder
from xtr_gotenberg.builder import behavior


def test_every_exported_name_resolves() -> None:
    assert [name for name in builder.__all__ if not hasattr(builder, name)] == []


def test_it_exports_what_every_builder_is_made_of_and_the_behaviours_they_share() -> None:
    assert sorted(builder.__all__) == [
        "AbstractBuilder",
        "AbstractFileBuilder",
        "AbstractJsonBuilder",
        "ArchivesBehavior",
        "BodyBag",
        "BuilderInterface",
        "ConfigurationNode",
        "DownloadFromBehavior",
        "FilesBehavior",
        "HeadersBag",
        "Payload",
        "StagesBehavior",
        "WebhookBehavior",
    ]


def test_the_behaviours_it_exports_are_those_of_the_behavior_package() -> None:
    assert all(getattr(builder, name) is getattr(behavior, name) for name in behavior.__all__)

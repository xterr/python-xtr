from __future__ import annotations

from xtr_gotenberg.builder import behavior


def test_every_exported_name_resolves() -> None:
    assert [name for name in behavior.__all__ if not hasattr(behavior, name)] == []


def test_it_exports_the_behaviours_builders_share() -> None:
    assert sorted(behavior.__all__) == [
        "ArchivesBehavior",
        "DownloadFromBehavior",
        "FilesBehavior",
        "StagesBehavior",
        "WebhookBehavior",
    ]

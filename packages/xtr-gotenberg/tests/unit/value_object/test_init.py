from __future__ import annotations

from xtr_gotenberg import value_object


def test_every_exported_name_resolves() -> None:
    assert [name for name in value_object.__all__ if not hasattr(value_object, name)] == []


def test_it_exports_every_value_object_and_the_json_they_turn_into() -> None:
    assert sorted(value_object.__all__) == [
        "Bookmark",
        "Cookie",
        "DownloadFrom",
        "EncryptionPermissions",
        "FileBookmarks",
        "HealthStatus",
        "JsonValue",
        "Placement",
        "RedactionRegion",
        "Version",
    ]

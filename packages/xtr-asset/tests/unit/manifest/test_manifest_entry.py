from __future__ import annotations

import dataclasses

import pytest

from xtr_asset import ManifestEntry


def test_an_entry_given_only_its_file_carries_nothing_else() -> None:
    entry = ManifestEntry(file="images/logo.9f2c.png")

    assert entry == ManifestEntry(
        file="images/logo.9f2c.png",
        css=(),
        imports=(),
        dynamic_imports=(),
        assets=(),
        is_entry=False,
        integrity=None,
        src=None,
    )


@pytest.mark.parametrize("field", [field.name for field in dataclasses.fields(ManifestEntry)])
def test_an_entry_cannot_be_changed_once_read(field: str) -> None:
    entry = ManifestEntry(file="assets/main-A1.js")

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(entry, field, "assets/main-Z9.js")

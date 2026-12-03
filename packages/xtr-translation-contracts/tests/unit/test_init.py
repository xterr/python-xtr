"""The import package is importable, exports what it names and ships its typing marker."""

from __future__ import annotations

from importlib.resources import files

import xtr_translation_contracts


def test_the_package_ships_its_typing_marker() -> None:
    assert files("xtr_translation_contracts").joinpath("py.typed").is_file()


def test_every_exported_name_resolves() -> None:
    missing = [
        name
        for name in xtr_translation_contracts.__all__
        if not hasattr(xtr_translation_contracts, name)
    ]

    assert missing == []

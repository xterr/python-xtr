"""The shipped translations of the security messages are readable as package resources."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from importlib.resources import files
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from importlib.resources.abc import Traversable

# The whole set of locales the messages are translated into, as shipped. Pinning the
# count keeps a lost or an unreviewed extra file from passing unnoticed.
LOCALE_COUNT = 61

XLIFF_12_NAMESPACE = "urn:oasis:names:tc:xliff:document:1.2"


def translation_files() -> list[Traversable]:
    translations = files("xtr_security_core").joinpath("translations")

    return sorted(
        (entry for entry in translations.iterdir() if entry.name.endswith(".xlf")),
        key=lambda entry: entry.name,
    )


def test_every_locale_ships_with_the_package() -> None:
    names = [entry.name for entry in translation_files()]

    assert len(names) == LOCALE_COUNT
    assert all(name.startswith("security.") for name in names)
    assert "security.en.xlf" in names
    assert "security.fr.xlf" in names


def test_every_shipped_locale_reads_as_xliff_12() -> None:
    for entry in translation_files():
        root = ET.fromstring(entry.read_text(encoding="utf-8"))  # noqa: S314 — files we ship

        assert root.tag == f"{{{XLIFF_12_NAMESPACE}}}xliff", entry.name
        assert root.get("version") == "1.2", entry.name
        assert root.findall(f".//{{{XLIFF_12_NAMESPACE}}}trans-unit"), entry.name

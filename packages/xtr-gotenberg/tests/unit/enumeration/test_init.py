"""Every enumeration the pinned field table lists has its class, with exactly its values."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final, cast

import pytest

from tests.support.field_table import TABLE
from xtr_gotenberg import enumeration
from xtr_gotenberg.enumeration import (
    AttachmentRelationship,
    ColorTarget,
    ConsoleMessageType,
    CookieSameSite,
    EmulatedMediaType,
    EncryptionAlgorithm,
    EncryptionPermission,
    ExtractTextFormat,
    FacturXLevel,
    FileBookmarkLabel,
    HttpMethod,
    ImageResolutionDpi,
    InitialView,
    LibreOfficeExtension,
    Magnification,
    NativePdfa,
    NativePdfua,
    PageLayout,
    PaperSize,
    RemediationProfile,
    RenderFormat,
    ScreenshotFormat,
    StageOperation,
    StampImageExtension,
    StampPosition,
    StandardFont,
    Unit,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from enum import IntEnum, StrEnum


def _table_values() -> dict[str, list[str | int]]:
    table = cast("dict[str, object]", json.loads(TABLE.read_text(encoding="utf-8")))
    listed = cast("dict[str, dict[str, object]]", table["enumerations"])
    return {name: cast("list[str | int]", facts["values"]) for name, facts in listed.items()}


_TABLE_VALUES: Final = _table_values()

_CLASS_OF: Final[Mapping[str, type[StrEnum | IntEnum]]] = {
    "AttachmentRelationship": AttachmentRelationship,
    "ColorTarget": ColorTarget,
    "ConsoleMessageType": ConsoleMessageType,
    "CookieSameSite": CookieSameSite,
    "EmulatedMediaType": EmulatedMediaType,
    "EncryptionAlgorithm": EncryptionAlgorithm,
    "EncryptionPermission": EncryptionPermission,
    "ExtractTextFormat": ExtractTextFormat,
    "FacturXLevel": FacturXLevel,
    "FileBookmarkLabel": FileBookmarkLabel,
    "ImageResolutionDpi": ImageResolutionDpi,
    "InitialView": InitialView,
    "LibreOfficeExtension": LibreOfficeExtension,
    "Magnification": Magnification,
    "NativePdfa": NativePdfa,
    "NativePdfua": NativePdfua,
    "PageLayout": PageLayout,
    "PaperSize": PaperSize,
    "RemediationProfile": RemediationProfile,
    "RenderFormat": RenderFormat,
    "ScreenshotFormat": ScreenshotFormat,
    "StageOperation": StageOperation,
    "StampImageExtension": StampImageExtension,
    "StampPosition": StampPosition,
    "StandardFont": StandardFont,
    "Unit": Unit,
    # The table names it after the header taking it; it is the HTTP method a webhook uses.
    "WebhookMethod": HttpMethod,
}
"""The class of each enumeration the table lists, by the table's name for it."""


def test_every_enumeration_the_table_lists_has_its_class() -> None:
    assert sorted(_CLASS_OF) == sorted(_TABLE_VALUES)


@pytest.mark.parametrize("name", sorted(_TABLE_VALUES))
def test_its_members_are_the_values_gotenberg_takes_in_the_table_order(name: str) -> None:
    assert [member.value for member in _CLASS_OF[name]] == _TABLE_VALUES[name]


def test_every_exported_name_resolves() -> None:
    assert [name for name in enumeration.__all__ if not hasattr(enumeration, name)] == []


def test_it_exports_every_enumeration_and_the_paper_size_contract() -> None:
    by_hand = {"Disposition", "FileOrder", "PaperSizeInterface"}

    assert sorted(enumeration.__all__) == sorted(
        {cls.__name__ for cls in _CLASS_OF.values()} | by_hand
    )

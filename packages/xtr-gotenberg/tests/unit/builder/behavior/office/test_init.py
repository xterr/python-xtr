from __future__ import annotations

from xtr_gotenberg.builder.behavior import office


def test_every_exported_name_resolves() -> None:
    assert [name for name in office.__all__ if not hasattr(office, name)] == []


def test_it_exports_the_behaviours_of_an_office_conversion() -> None:
    assert sorted(office.__all__) == [
        "ExportBehavior",
        "ImagesBehavior",
        "NativePdfFormatsBehavior",
        "NativeWatermarkBehavior",
        "PagePropertiesBehavior",
        "ViewerPreferencesBehavior",
    ]

from __future__ import annotations

from xtr_gotenberg.builder.behavior import chromium


def test_every_exported_name_resolves() -> None:
    assert [name for name in chromium.__all__ if not hasattr(chromium, name)] == []


def test_it_exports_the_behaviours_chromium_builders_share() -> None:
    assert sorted(chromium.__all__) == [
        "AssetBehavior",
        "BUILDER_CONTEXT_KEY",
        "ContentBehavior",
        "CookieBehavior",
        "CustomHttpHeadersBehavior",
        "EmulatedMediaFeaturesBehavior",
        "EmulatedMediaTypeBehavior",
        "FailOnBehavior",
        "HeaderFooterBehavior",
        "MarkdownFilesBehavior",
        "PdfPagePropertiesBehavior",
        "PerformanceModeBehavior",
        "ScreenshotPagePropertiesBehavior",
        "WaitBeforeRenderingBehavior",
    ]

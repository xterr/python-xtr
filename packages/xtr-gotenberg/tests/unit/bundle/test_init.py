from __future__ import annotations

import dataclasses
from typing import cast

from xtr_gotenberg import bundle
from xtr_gotenberg.bundle import PdfDefaultOptionsConfig, ScreenshotDefaultOptionsConfig


def test_every_exported_name_resolves() -> None:
    assert [name for name in bundle.__all__ if not hasattr(bundle, name)] == []


def test_it_exports_the_bundle_its_configuration_and_the_defaults_of_every_builder() -> None:
    defaults = [
        type(cast("object", getattr(group, field.name))).__name__
        for group in (PdfDefaultOptionsConfig(), ScreenshotDefaultOptionsConfig())
        for field in dataclasses.fields(group)
    ]

    assert sorted(bundle.__all__) == sorted(
        [
            "GOTENBERG_CHANNEL",
            "GotenbergBundle",
            "DefaultOptionsConfig",
            "GotenbergConfig",
            "PdfDefaultOptionsConfig",
            "ScreenshotDefaultOptionsConfig",
            "WebhookConfig",
            *defaults,
        ]
    )

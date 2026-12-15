from __future__ import annotations

from xtr_gotenberg.bundle import (
    DefaultOptionsConfig,
    PdfDefaultOptionsConfig,
    ScreenshotDefaultOptionsConfig,
)


def test_with_nothing_configured_every_builder_starts_from_no_default_and_no_webhook() -> None:
    config = DefaultOptionsConfig()

    assert (config.pdf, config.screenshot, config.webhook) == (
        PdfDefaultOptionsConfig(),
        ScreenshotDefaultOptionsConfig(),
        None,
    )


def test_it_holds_the_webhook_every_builder_names_by_default() -> None:
    assert DefaultOptionsConfig(webhook="billing").webhook == "billing"

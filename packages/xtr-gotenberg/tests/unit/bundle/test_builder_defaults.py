from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

from tests.support.facade_services import FacadeServices
from xtr_gotenberg.builder import pdf, screenshot
from xtr_gotenberg.bundle import (
    DefaultOptionsConfig,
    HtmlPdfOptionsConfig,
    MergePdfOptionsConfig,
    PdfDefaultOptionsConfig,
    ScreenshotDefaultOptionsConfig,
    UrlScreenshotOptionsConfig,
)
from xtr_gotenberg.bundle._builder_defaults import builder_defaults
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.enumeration import ScreenshotFormat
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from xtr_gotenberg.builder import AbstractBuilder

_EVERY_BUILDER: Final[tuple[type[AbstractBuilder[object, object]], ...]] = (
    *(getattr(pdf, name) for name in pdf.__all__),
    *(getattr(screenshot, name) for name in screenshot.__all__),
)
_DOWNLOAD: Final = DownloadFrom("https://example.com/page.html")


def _configurator(default_options: DefaultOptionsConfig) -> BuilderConfigurator:
    return BuilderConfigurator(builder_defaults(default_options))


def test_with_nothing_configured_no_builder_has_a_default() -> None:
    assert builder_defaults(DefaultOptionsConfig()) == {}


def test_each_default_set_goes_to_the_builder_class_of_its_options() -> None:
    options = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(html=HtmlPdfOptionsConfig(landscape=True, scale=1.5))
    )

    assert builder_defaults(options) == {pdf.HtmlPdfBuilder: {"landscape": True, "scale": 1.5}}


def test_a_default_set_to_false_is_given_too() -> None:
    options = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(merge=MergePdfOptionsConfig(drop_signatures=False))
    )

    assert builder_defaults(options) == {pdf.MergePdfBuilder: {"drop_signatures": False}}


def test_the_default_webhook_goes_to_every_builder_that_takes_one() -> None:
    defaults = builder_defaults(DefaultOptionsConfig(webhook="billing"))

    assert defaults == {
        builder_class: {"webhook_configuration": "billing"}
        for builder_class in _EVERY_BUILDER
        if "webhook_configuration" in builder_class.configuration_nodes()
    }


def test_a_builder_s_own_webhook_wins_over_the_default_one() -> None:
    options = DefaultOptionsConfig(
        webhook="billing",
        screenshot=ScreenshotDefaultOptionsConfig(
            url=UrlScreenshotOptionsConfig(webhook_configuration="archive")
        ),
    )

    assert builder_defaults(options)[screenshot.UrlScreenshotBuilder] == {
        "webhook_configuration": "archive"
    }


def test_a_new_html_builder_is_landscape_when_configured_so() -> None:
    options = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(html=HtmlPdfOptionsConfig(landscape=True))
    )

    builder = FacadeServices().gotenberg_pdf(_configurator(options)).html()

    assert builder.build_payload().body["landscape"] == "true"


def test_a_tuple_of_defaults_reaches_a_setter_taking_any_number_of_values() -> None:
    options = DefaultOptionsConfig(
        screenshot=ScreenshotDefaultOptionsConfig(
            url=UrlScreenshotOptionsConfig(download_from=(_DOWNLOAD,), format=ScreenshotFormat.JPEG)
        )
    )

    body = FacadeServices().gotenberg_screenshot(_configurator(options)).url().build_payload().body

    assert (json.loads(str(body["downloadFrom"])), body["format"]) == (
        [_DOWNLOAD.to_json()],
        "jpeg",
    )

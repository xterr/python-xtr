from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final, get_protocol_members

import pytest

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import GotenbergScreenshot, GotenbergScreenshotInterface
from xtr_gotenberg.builder import screenshot
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_gotenberg.builder import AbstractBuilder

type _Make = Callable[[GotenbergScreenshot], AbstractBuilder[object, object]]

_ROUTES: Final[tuple[tuple[_Make, type[AbstractBuilder[object, object]], str], ...]] = (
    (GotenbergScreenshot.html, screenshot.HtmlScreenshotBuilder, "forms/chromium/screenshot/html"),
    (GotenbergScreenshot.url, screenshot.UrlScreenshotBuilder, "forms/chromium/screenshot/url"),
    (
        GotenbergScreenshot.markdown,
        screenshot.MarkdownScreenshotBuilder,
        "forms/chromium/screenshot/markdown",
    ),
)
"""Each method of the facade, the builder it makes, and the route that builder sends to."""

_IDS: Final = [make.__name__ for make, _, _ in _ROUTES]
_MAKES: Final = [make for make, _, _ in _ROUTES]
_BUILDERS: Final = [(make, builder_class) for make, builder_class, _ in _ROUTES]
_DOWNLOAD: Final = DownloadFrom("https://example.com/page.html")


def test_the_routes_cover_every_method_of_the_interface() -> None:
    assert sorted(_IDS) == sorted(get_protocol_members(GotenbergScreenshotInterface))


def test_the_routes_cover_every_screenshot_builder() -> None:
    assert sorted(builder_class.__name__ for _, builder_class, _ in _ROUTES) == sorted(
        screenshot.__all__
    )


def test_it_is_a_screenshot_facade() -> None:
    assert isinstance(FacadeServices().gotenberg_screenshot(), GotenbergScreenshotInterface)


@pytest.mark.parametrize(("make", "builder_class", "endpoint"), _ROUTES, ids=_IDS)
def test_each_method_makes_the_builder_of_its_route(
    make: _Make, builder_class: type[AbstractBuilder[object, object]], endpoint: str
) -> None:
    builder = make(FacadeServices().gotenberg_screenshot())

    assert (type(builder), builder._endpoint) == (builder_class, endpoint)


@pytest.mark.parametrize("make", _MAKES, ids=_IDS)
def test_each_call_makes_a_new_builder(make: _Make) -> None:
    facade = FacadeServices().gotenberg_screenshot()

    assert make(facade) is not make(facade)


@pytest.mark.parametrize("make", _MAKES, ids=_IDS)
def test_each_builder_is_made_from_the_client_of_the_facade(make: _Make) -> None:
    services = FacadeServices()

    builder = make(services.gotenberg_screenshot())

    assert (builder._client, builder._version_fetcher, builder._logger) == (
        services.client,
        services.version_fetcher,
        services.logger,
    )


@pytest.mark.parametrize(("make", "builder_class"), _BUILDERS, ids=_IDS)
def test_each_builder_takes_the_defaults_configured_for_its_class(
    make: _Make, builder_class: type[AbstractBuilder[object, object]]
) -> None:
    configurator = BuilderConfigurator({builder_class: {"download_from": (_DOWNLOAD,)}})

    body = make(FacadeServices().gotenberg_screenshot(configurator)).build_payload().body

    assert json.loads(str(body["downloadFrom"])) == [_DOWNLOAD.to_json()]

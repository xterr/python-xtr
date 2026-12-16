from __future__ import annotations

from typing import TYPE_CHECKING, cast

from tests.support.facade_services import FacadeServices
from xtr_gotenberg.data_collector._builders import BUILDERS_BY_ROUTE
from xtr_gotenberg.gotenberg_pdf_interface import GotenbergPdfInterface
from xtr_gotenberg.gotenberg_screenshot_interface import GotenbergScreenshotInterface

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_gotenberg.builder import AbstractBuilder


def _every_builder() -> list[AbstractBuilder[object, object]]:
    """Return a builder of each facade method, for every route a builder sends to."""
    services = FacadeServices()
    made: list[AbstractBuilder[object, object]] = []
    for facade, interface in (
        (services.gotenberg_pdf(), GotenbergPdfInterface),
        (services.gotenberg_screenshot(), GotenbergScreenshotInterface),
    ):
        for name in sorted(name for name in dir(interface) if not name.startswith("_")):
            method = cast("Callable[[], AbstractBuilder[object, object]]", getattr(facade, name))
            made.append(method())
    return made


def test_every_builder_sends_to_a_route_of_its_own() -> None:
    builders = _every_builder()

    assert len({builder._endpoint for builder in builders}) == len(builders)


def test_each_route_names_the_builder_sending_to_it() -> None:
    builders = _every_builder()

    named = {builder._endpoint: BUILDERS_BY_ROUTE.get(builder._endpoint) for builder in builders}

    assert named == {builder._endpoint: type(builder).__name__ for builder in builders}


def test_no_route_is_named_that_no_builder_sends_to() -> None:
    routes = {builder._endpoint for builder in _every_builder()}

    assert set(BUILDERS_BY_ROUTE) - routes == set()

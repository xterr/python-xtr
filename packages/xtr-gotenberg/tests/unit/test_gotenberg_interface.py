from __future__ import annotations

from typing import get_protocol_members

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import GotenbergInterface, GotenbergPdf, GotenbergScreenshot
from xtr_gotenberg.value_object import HealthStatus
from xtr_gotenberg.value_object.version import Version


class _Facade:
    """A facade written without the interface, which still satisfies it by shape."""

    def __init__(self) -> None:
        self._services: FacadeServices = FacadeServices()

    def pdf(self) -> GotenbergPdf:
        return self._services.gotenberg_pdf()

    def screenshot(self) -> GotenbergScreenshot:
        return self._services.gotenberg_screenshot()

    async def health(self) -> HealthStatus:
        return HealthStatus(up=True, details={})

    async def version(self) -> Version:
        return Version.parse("9.14.0")


def test_it_offers_the_two_facades_and_the_server_s_health_and_version() -> None:
    assert sorted(get_protocol_members(GotenbergInterface)) == [
        "health",
        "pdf",
        "screenshot",
        "version",
    ]


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Facade(), GotenbergInterface)


def test_a_class_without_health_does_not_satisfy_the_interface() -> None:
    class _NoHealth:
        def pdf(self) -> GotenbergPdf:
            return FacadeServices().gotenberg_pdf()

        def screenshot(self) -> GotenbergScreenshot:
            return FacadeServices().gotenberg_screenshot()

        async def version(self) -> Version:
            return Version.parse("9.14.0")

    assert not isinstance(_NoHealth(), GotenbergInterface)

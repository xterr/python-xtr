from __future__ import annotations

import pytest

from tests.support.facade_services import FacadeServices
from xtr_gotenberg import Gotenberg, GotenbergInterface
from xtr_gotenberg.value_object import HealthStatus
from xtr_gotenberg.value_object.version import Version


def _gotenberg(services: FacadeServices) -> Gotenberg:
    return Gotenberg(services.gotenberg_pdf(), services.gotenberg_screenshot(), services.client)


def test_it_is_a_gotenberg_facade() -> None:
    assert isinstance(_gotenberg(FacadeServices()), GotenbergInterface)


def test_pdf_hands_back_the_pdf_facade_it_was_given() -> None:
    services = FacadeServices()
    gotenberg_pdf = services.gotenberg_pdf()

    gotenberg = Gotenberg(gotenberg_pdf, services.gotenberg_screenshot(), services.client)

    assert gotenberg.pdf() is gotenberg_pdf


def test_screenshot_hands_back_the_screenshot_facade_it_was_given() -> None:
    services = FacadeServices()
    gotenberg_screenshot = services.gotenberg_screenshot()

    gotenberg = Gotenberg(services.gotenberg_pdf(), gotenberg_screenshot, services.client)

    assert gotenberg.screenshot() is gotenberg_screenshot


@pytest.mark.anyio
async def test_health_is_the_health_the_server_reports() -> None:
    services = FacadeServices()
    services.client.health_status = HealthStatus(up=False, details={"chromium": {"status": "down"}})

    health = await _gotenberg(services).health()

    assert health is services.client.health_status


@pytest.mark.anyio
async def test_version_is_the_release_the_server_reports() -> None:
    services = FacadeServices()
    services.client.server_version = Version.parse("9.15.1")

    version = await _gotenberg(services).version()

    assert version is services.client.server_version


@pytest.mark.anyio
async def test_neither_health_nor_version_sends_a_document_request() -> None:
    services = FacadeServices()
    gotenberg = _gotenberg(services)

    _ = await gotenberg.health()
    _ = await gotenberg.version()

    assert services.client.calls == []

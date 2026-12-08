"""Reaching the manager of the trusted browsers only when a sign-in needs it."""

from __future__ import annotations

import pytest

from tests.support.trusted_devices import TrustedDevices
from xtr_security_two_factor.trusted_device._manager_provider import manager_provider
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

pytestmark = pytest.mark.anyio


async def test_a_manager_handed_in_is_given_as_it_is() -> None:
    manager = TrustedDevices().manager

    assert await manager_provider(manager)() is manager


async def test_a_function_building_one_is_called_when_the_manager_is_asked_for() -> None:
    manager = TrustedDevices().manager
    built: list[TrustedDeviceManagerInterface] = []

    async def build() -> TrustedDeviceManagerInterface:
        built.append(manager)
        return manager

    provide = manager_provider(build)

    assert built == []
    assert await provide() is manager
    assert built == [manager]

"""Reaching the manager of the trusted browsers only when a sign-in needs it."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest

from tests.support.sign_in import a_user
from tests.support.trusted_devices import Browser, TrustedDevices
from tests.support.wiring import OneServiceLocator
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Hashable

    from xtr_dependency_injection import ServiceLocator

pytestmark = pytest.mark.anyio

_ADA = a_user()


def _on_first_use(
    trusted: TrustedDevices,
) -> tuple[TrustedDeviceManagerInterface, OneServiceLocator[TrustedDeviceManagerInterface]]:
    """Return the manager ``trusted`` holds, reached on first use, and the locator it asks."""
    locator = OneServiceLocator[TrustedDeviceManagerInterface](trusted.manager)
    return trusted_device_manager_on_first_use(locator.as_locator()), locator


@final
class _UnbuildableManagers:
    """A locator whose manager cannot be built: its secret was left unset."""

    async def get(self, key: Hashable | None) -> TrustedDeviceManagerInterface:
        del key
        raise InvalidConfigurationError('Set "trusted_device.secret".')

    def as_locator(self) -> ServiceLocator[TrustedDeviceManagerInterface]:
        return cast("ServiceLocator[TrustedDeviceManagerInterface]", cast("object", self))


def test_it_stands_in_for_the_manager() -> None:
    manager, _ = _on_first_use(TrustedDevices())

    assert isinstance(manager, TrustedDeviceManagerInterface)


def test_it_builds_nothing_until_it_is_used() -> None:
    _, locator = _on_first_use(TrustedDevices())

    assert locator.asked == 0


def test_a_manager_that_cannot_be_built_is_refused_only_once_it_is_used() -> None:
    manager = trusted_device_manager_on_first_use(_UnbuildableManagers().as_locator())

    assert isinstance(manager, TrustedDeviceManagerInterface)


async def test_the_refusal_to_build_the_manager_reaches_its_first_use() -> None:
    manager = trusted_device_manager_on_first_use(_UnbuildableManagers().as_locator())

    with pytest.raises(InvalidConfigurationError, match=r"trusted_device\.secret"):
        _ = await manager.is_trusted_device(_ADA, Browser().request(), "main")


async def test_it_asks_whether_a_user_may_trust_a_browser_of_the_manager() -> None:
    manager, _ = _on_first_use(TrustedDevices())

    assert await manager.can_set_trusted_device(_ADA, Browser().request(), "main")


async def test_a_browser_it_trusts_is_one_the_manager_trusts() -> None:
    trusted, browser = TrustedDevices(), Browser()
    manager, _ = _on_first_use(trusted)

    await manager.add_trusted_device(_ADA, browser.request(), "main", realm="staff")
    _ = browser.take()

    assert await trusted.manager.is_trusted_device(_ADA, browser.request(), "main", realm="staff")


async def test_it_tells_a_browser_the_manager_trusts() -> None:
    trusted, browser = TrustedDevices(), Browser()
    await trusted.manager.add_trusted_device(_ADA, browser.request(), "main")
    _ = browser.take()
    manager, _ = _on_first_use(trusted)

    assert await manager.is_trusted_device(_ADA, browser.request(), "main")


async def test_a_browser_it_forgets_is_forgotten_by_the_manager() -> None:
    trusted, browser = TrustedDevices(), Browser()
    await trusted.manager.add_trusted_device(_ADA, browser.request(), "main")
    [device] = await trusted.repository.list("default", "ada")
    manager, _ = _on_first_use(trusted)

    await manager.forget(device)

    assert not await trusted.repository.list("default", "ada")


async def test_every_browser_it_forgets_for_a_user_is_forgotten_by_the_manager() -> None:
    trusted = TrustedDevices()
    for _ in range(2):
        await trusted.manager.add_trusted_device(_ADA, Browser().request(), "main")
    manager, _ = _on_first_use(trusted)

    await manager.forget_all("ada")

    assert not await trusted.repository.list("default", "ada")


async def test_the_manager_is_built_once_however_often_it_is_used() -> None:
    manager, locator = _on_first_use(TrustedDevices())

    for _ in range(3):
        _ = await manager.can_set_trusted_device(_ADA, Browser().request(), "main")

    assert locator.asked == 1


def test_it_is_described_by_its_type_alone() -> None:
    manager, _ = _on_first_use(TrustedDevices())

    assert repr(manager) == "LazyTrustedDeviceManager()"

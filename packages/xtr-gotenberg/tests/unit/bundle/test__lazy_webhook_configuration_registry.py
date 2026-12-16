from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_dependency_injection import ServiceLocator
from xtr_service_contracts import ContainerInterface

from xtr_gotenberg.bundle._lazy_webhook_configuration_registry import (
    LazyWebhookConfigurationRegistry,
)
from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistryInterface

if TYPE_CHECKING:
    from collections.abc import Hashable, Mapping

pytestmark = pytest.mark.anyio

_BILLING = WebhookConfiguration("https://billing.test/file", "https://billing.test/events")
_REPORTS = WebhookConfiguration("https://reports.test/file", "https://reports.test/events")


@final
class _Building(ContainerInterface):
    """Holds webhooks as a container holds services, noting each one it is asked to build."""

    def __init__(self, webhooks: Mapping[str, WebhookConfiguration]) -> None:
        self._webhooks = webhooks
        self.built: list[Hashable] = []

    @override
    async def get[T](self, service: type[T], /, qualifier: Hashable | None = None) -> T:
        del service
        self.built.append(qualifier)
        # Asked for webhooks alone, by the registry's locator.
        return cast("T", self._webhooks[str(qualifier)])

    @override
    def has(self, service: type[object], /, qualifier: Hashable | None = None) -> bool:
        del service
        return str(qualifier) in self._webhooks

    @override
    def get_parameter(self, name: str, /) -> object:
        raise LookupError(name)

    @override
    def has_parameter(self, name: str, /) -> bool:
        del name
        return False


def _registry(container: _Building, *names: str) -> LazyWebhookConfigurationRegistry:
    """A registry over ``names``, found in ``container``."""
    locator: ServiceLocator[WebhookConfiguration] = ServiceLocator(
        container, {name: (WebhookConfiguration, name) for name in names}
    )
    return LazyWebhookConfigurationRegistry(locator)


def test_it_is_a_webhook_configuration_registry() -> None:
    registry = _registry(_Building({}))

    assert isinstance(registry, WebhookConfigurationRegistryInterface)


def test_making_it_builds_no_webhook() -> None:
    container = _Building({"billing": _BILLING})

    _ = _registry(container, "billing")

    assert container.built == []


async def test_it_builds_the_webhook_named_and_only_that_one() -> None:
    container = _Building({"billing": _BILLING, "reports": _REPORTS})
    registry = _registry(container, "billing", "reports")

    webhook = await registry.get("reports")

    assert (webhook, container.built) == (_REPORTS, ["reports"])


async def test_a_name_no_webhook_is_configured_under_is_refused_naming_those_that_are() -> None:
    container = _Building({"billing": _BILLING, "reports": _REPORTS})
    registry = _registry(container, "reports", "billing")

    with pytest.raises(WebhookConfigurationError, match=r"'invoices'.*'billing', 'reports'"):
        _ = await registry.get("invoices")

    assert container.built == []


async def test_a_name_is_refused_saying_so_when_no_webhook_is_configured() -> None:
    with pytest.raises(WebhookConfigurationError, match=r"'invoices'.*none"):
        _ = await _registry(_Building({})).get("invoices")

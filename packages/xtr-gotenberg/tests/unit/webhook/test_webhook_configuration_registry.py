from __future__ import annotations

import pytest

from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.webhook import (
    WebhookConfiguration,
    WebhookConfigurationRegistry,
    WebhookConfigurationRegistryInterface,
)

pytestmark = pytest.mark.anyio

_BILLING = WebhookConfiguration(
    "https://billing.example.com/file", "https://billing.example.com/ev"
)
_REPORTS = WebhookConfiguration(
    "https://reports.example.com/file", "https://reports.example.com/ev"
)


def test_it_is_a_webhook_configuration_registry() -> None:
    assert isinstance(WebhookConfigurationRegistry({}), WebhookConfigurationRegistryInterface)


async def test_it_hands_back_the_webhook_configured_under_a_name() -> None:
    registry = WebhookConfigurationRegistry({"billing": _BILLING, "reports": _REPORTS})

    assert await registry.get("reports") is _REPORTS


async def test_a_name_nothing_is_configured_under_is_refused_naming_those_that_are() -> None:
    registry = WebhookConfigurationRegistry({"reports": _REPORTS, "billing": _BILLING})

    with pytest.raises(WebhookConfigurationError, match=r"'invoices'.*'billing', 'reports'"):
        _ = await registry.get("invoices")


async def test_a_name_is_refused_saying_so_when_no_webhook_is_configured() -> None:
    with pytest.raises(WebhookConfigurationError, match=r"'invoices'.*none"):
        _ = await WebhookConfigurationRegistry({}).get("invoices")


async def test_what_it_was_given_changing_afterwards_does_not_change_it() -> None:
    configurations = {"billing": _BILLING}
    registry = WebhookConfigurationRegistry(configurations)

    configurations["reports"] = _REPORTS

    with pytest.raises(WebhookConfigurationError):
        _ = await registry.get("reports")

from __future__ import annotations

import pytest

from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistryInterface


class _OneWebhook:
    """A registry written without the interface, which still satisfies it by shape."""

    async def get(self, name: str) -> WebhookConfiguration:
        return WebhookConfiguration(f"https://{name}.example.com", "https://events.example.com")


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_OneWebhook(), WebhookConfigurationRegistryInterface)


def test_a_class_without_get_does_not_satisfy_the_interface() -> None:
    class _WithoutGet:
        pass

    assert not isinstance(_WithoutGet(), WebhookConfigurationRegistryInterface)


@pytest.mark.anyio
async def test_a_registry_hands_back_the_webhook_named() -> None:
    registry: WebhookConfigurationRegistryInterface = _OneWebhook()

    assert (await registry.get("ci")).success_url == "https://ci.example.com"

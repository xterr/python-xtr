from __future__ import annotations

from xtr_gotenberg import webhook


def test_every_exported_name_resolves() -> None:
    assert [name for name in webhook.__all__ if not hasattr(webhook, name)] == []


def test_it_exports_the_named_webhooks_and_where_they_are_kept() -> None:
    assert sorted(webhook.__all__) == [
        "WebhookConfiguration",
        "WebhookConfigurationRegistry",
        "WebhookConfigurationRegistryInterface",
    ]

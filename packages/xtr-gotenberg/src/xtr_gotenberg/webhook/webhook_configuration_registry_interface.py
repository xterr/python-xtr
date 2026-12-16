"""Where the webhooks an application configured are found by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from .webhook_configuration import WebhookConfiguration

__all__ = ["WebhookConfigurationRegistryInterface"]


@runtime_checkable
class WebhookConfigurationRegistryInterface(Protocol):
    """Holds the webhooks an application configured, each under a name.

    A builder told to use a named webhook asks for it here, as its request goes out, so the
    URLs and the credentials of a webhook are written once, in the configuration, and never in
    the code making the documents. Asked for as it is needed, a registry may read each webhook
    then — from the environment, say — and a webhook nobody names is never read.
    """

    async def get(self, name: str) -> WebhookConfiguration:
        """Return the webhook configured under ``name``.

        Raises:
            WebhookConfigurationError: When no webhook is configured under that name.
        """
        ...

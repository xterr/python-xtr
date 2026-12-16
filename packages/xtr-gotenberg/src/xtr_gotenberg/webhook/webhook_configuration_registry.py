"""The webhooks an application configured, kept by name."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.exception import WebhookConfigurationError

from .webhook_configuration_registry_interface import WebhookConfigurationRegistryInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .webhook_configuration import WebhookConfiguration

__all__ = ["WebhookConfigurationRegistry"]


@final
class WebhookConfigurationRegistry(WebhookConfigurationRegistryInterface):
    """Holds the webhooks it is given, each under its name, for as long as it lives.

    Each one was checked when it was made, so a builder gets a webhook Gotenberg can deliver
    to, or an error naming those that exist.
    """

    __slots__ = ("_configurations",)

    def __init__(self, configurations: Mapping[str, WebhookConfiguration]) -> None:
        """Keep ``configurations``, as they are now.

        Args:
            configurations: Each webhook under the name a builder asks for it by; none at
                all for an application that configures no webhook.
        """
        self._configurations: dict[str, WebhookConfiguration] = dict(configurations)

    @override
    async def get(self, name: str) -> WebhookConfiguration:
        """Return the webhook configured under ``name``.

        Raises:
            WebhookConfigurationError: When no webhook is configured under that name.
        """
        configuration = self._configurations.get(name)
        if configuration is None:
            configured = ", ".join(map(repr, sorted(self._configurations))) or "none"
            raise WebhookConfigurationError(
                f"No webhook is configured under {name!r}; the configured ones: {configured}"
            )
        return configuration

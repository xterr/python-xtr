"""The configured webhooks, each read from its configuration the first time it is named."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator

    from xtr_gotenberg.webhook import WebhookConfiguration

__all__ = ["LazyWebhookConfigurationRegistry"]


@final
class LazyWebhookConfigurationRegistry(WebhookConfigurationRegistryInterface):
    """Finds each configured webhook among the container's services, built when first asked for.

    The bundle registers every webhook of the configuration as a service of its own, so the
    environment variables a webhook reads are read when a builder first sends to it — and only
    that webhook's. An application that leaves a webhook's variables unset still makes every
    document that names no webhook, or another one.
    """

    __slots__ = ("_webhooks",)

    def __init__(self, webhooks: ServiceLocator[WebhookConfiguration]) -> None:
        """Find the webhooks among ``webhooks``, keyed by the name each is configured under.

        Args:
            webhooks: Every configured webhook, none of them built yet.
        """
        self._webhooks = webhooks

    @override
    async def get(self, name: str) -> WebhookConfiguration:
        """Return the webhook configured under ``name``, read from its configuration now.

        Raises:
            WebhookConfigurationError: When no webhook is configured under that name.
            xtr_dependency_injection.exception.ServiceResolutionError: When it cannot be read,
                as the container reports any service it cannot build: a variable it reads is
                not set — a ``MissingEnvironmentVariableError`` as its cause — or a URL read
                is one Gotenberg refuses — a :class:`WebhookConfigurationError`.
        """
        if not self._webhooks.has(name):
            known = sorted(map(str, self._webhooks.provided_services()))
            configured = ", ".join(map(repr, known)) or "none"
            raise WebhookConfigurationError(
                f"No webhook is configured under {name!r}; the configured ones: {configured}"
            )
        return await self._webhooks.get(name)

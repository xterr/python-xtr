"""A webhook Gotenberg delivers documents to, configured once under a name."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import final

from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.webhook import WebhookConfiguration

from ._option_checks import is_set

__all__ = ["WebhookConfig"]


@final
@dataclass(frozen=True, slots=True)
class WebhookConfig:
    """A webhook Gotenberg delivers documents to, which a builder names to use it.

    Gotenberg uploads the document to ``success_url`` and posts how it went to
    ``events_url``; it takes a webhook only with both. The URLs are checked as the
    configuration is made, when both are written in it; read from the environment, once they
    are read. The extra headers are kept out of the ``repr``: they carry the credential the
    webhook asks for.

    Attributes:
        success_url: Where the document is uploaded.
        events_url: Where the ``webhook.success`` or ``webhook.error`` event is posted.
        method: The method the document is uploaded with; Gotenberg's ``POST`` when ``None``.
        extra_http_headers: Headers Gotenberg adds to both its requests.
    """

    success_url: str
    events_url: str
    method: HttpMethod | None = None
    extra_http_headers: Mapping[str, str] = field(default_factory=dict[str, str], repr=False)

    def __post_init__(self) -> None:
        """Refuse a URL Gotenberg refuses, or that no header can carry.

        Raises:
            WebhookConfigurationError: When either URL is not an absolute ``http`` or ``https``
                URL written in ASCII, without a space or a control character.
        """
        if is_set(self.success_url) and is_set(self.events_url):
            _ = self.to_webhook_configuration()

    def to_webhook_configuration(self) -> WebhookConfiguration:
        """Return the webhook a builder naming this one is given.

        Raises:
            WebhookConfigurationError: When either URL is one Gotenberg refuses.
        """
        return WebhookConfiguration(
            self.success_url,
            self.events_url,
            method=self.method,
            extra_http_headers=self.extra_http_headers,
        )

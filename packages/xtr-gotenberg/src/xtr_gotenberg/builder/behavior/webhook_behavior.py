"""The webhook Gotenberg delivers a file to, for a request answered later."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Self

from xtr_gotenberg.builder._control_characters import control_characters
from xtr_gotenberg.builder._webhook_delivery import (
    WEBHOOK_EVENTS_URL,
    WEBHOOK_EXTRA_HTTP_HEADERS,
    WEBHOOK_METHOD,
    WEBHOOK_URL,
    NamedWebhook,
)
from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node, normalize_headers
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.webhook import WebhookConfiguration

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from xtr_gotenberg.enumeration import HttpMethod
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["WebhookBehavior"]


class WebhookBehavior(BuilderInterface, ABC):
    """The webhook a request names, for Gotenberg to deliver the file to later.

    A request naming a webhook is sent with ``generate_async()``: Gotenberg answers at once,
    then uploads the file to one URL and posts how it went to another. It takes a webhook only
    with both, so both are always given together — as URLs, or as the name of a webhook the
    application configured, found in :attr:`_webhook_configuration_registry`, which a builder
    mixing this in supplies.
    """

    def webhook_url(
        self, success_url: str, events_url: str, method: HttpMethod | None = None
    ) -> Self:
        """Name the webhook by its URLs.

        Extra headers given before are kept: give them after, with
        :meth:`webhook_extra_headers`.

        Args:
            success_url: Where Gotenberg uploads the file.
            events_url: Where Gotenberg posts whether the file was made, and why not.
            method: The method the file is uploaded with; ``None`` leaves Gotenberg's own,
                ``POST``.

        Returns:
            This builder.

        Raises:
            WebhookConfigurationError: When either URL is not an absolute ``http`` or
                ``https`` URL an HTTP header can carry.
        """
        webhook = WebhookConfiguration(success_url, events_url, method=method)
        headers = self.get_headers_bag()
        headers.set(WEBHOOK_URL, webhook.success_url)
        headers.set(WEBHOOK_EVENTS_URL, webhook.events_url)
        if method is None:
            headers.unset(WEBHOOK_METHOD)
        else:
            headers.set(WEBHOOK_METHOD, method)
        return self

    def webhook_extra_headers(self, headers: Mapping[str, str]) -> Self:
        """Give the headers Gotenberg adds to both its webhook requests, in place of any before.

        Args:
            headers: Each header's name and value — the credential the webhook asks for.
                None at all sends none.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a name or a value holds a control
                character: Gotenberg sends each as an HTTP header of both its webhook
                requests, which a line break would end. The error names the header, never its
                value. The headers given before are then kept.
        """
        for name, value in headers.items():
            held = control_characters(name + value)
            if held:
                raise InvalidBuilderConfigurationError(
                    f"Gotenberg sends the webhook's extra header {name!r} as an HTTP header, "
                    "which cannot hold a control character, and the header holds "
                    f"{', '.join(map(repr, held))}"
                )
        if headers:
            self.get_headers_bag().set(WEBHOOK_EXTRA_HTTP_HEADERS, dict(headers))
        else:
            self.get_headers_bag().unset(WEBHOOK_EXTRA_HTTP_HEADERS)
        return self

    @configuration_node
    def webhook_configuration(self, name: str) -> Self:
        """Name a webhook the application configured, in place of the whole webhook before.

        Its URLs, its method and its extra headers replace those given before, so nothing
        meant for another webhook — its credential above all — reaches this one. The webhook
        is read from the registry only as the request goes out — what its configuration
        reads from the environment is read then — and a URL or extra headers given after
        this take the place of its own.

        Args:
            name: The name the webhook is configured under. A name no webhook is configured
                under is refused by ``generate_async()``, before anything is sent, with a
                :class:`~xtr_gotenberg.exception.WebhookConfigurationError`.

        Returns:
            This builder.
        """
        named = NamedWebhook(name, self._webhook_configuration_registry)
        headers = self.get_headers_bag()
        for header in (WEBHOOK_URL, WEBHOOK_EVENTS_URL, WEBHOOK_METHOD, WEBHOOK_EXTRA_HTTP_HEADERS):
            headers.set(header, named)
        return self

    @property
    @abstractmethod
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""

    @normalize_headers(WEBHOOK_EXTRA_HTTP_HEADERS)
    def _normalize_webhook_extra_headers(
        self, name: str, headers: Mapping[str, str]
    ) -> Iterator[tuple[str, object]]:
        """Send the extra headers as a JSON object written in ASCII.

        An HTTP header carries ASCII only: a value holding anything else is escaped by JSON,
        and read back whole by Gotenberg.
        """
        yield name, json.dumps(dict(headers), separators=(",", ":"))

"""Whether a request is answered at a webhook: the headers naming one, and the check of them.

The webhook behaviour writes the headers; every builder reads them, since a request naming a
webhook is answered there, later, and can only be sent by ``generate_async()``.

A webhook named by what the application configured is held in its headers' place as a
:class:`NamedWebhook` and read from the registry only as the request goes out, so what its
configuration reads from the environment is read then, and only for a request naming it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

if TYPE_CHECKING:
    from .headers_bag import HeadersBag

__all__ = [
    "WEBHOOK_EVENTS_URL",
    "WEBHOOK_EXTRA_HTTP_HEADERS",
    "WEBHOOK_METHOD",
    "WEBHOOK_URL",
    "NamedWebhook",
    "check_delivery",
    "read_named_webhook",
    "refuse_unread_webhook",
]

WEBHOOK_URL: Final = "Gotenberg-Webhook-Url"
"""Where Gotenberg uploads the file it made."""

WEBHOOK_EVENTS_URL: Final = "Gotenberg-Webhook-Events-Url"
"""Where Gotenberg posts whether the file was made, and why not when it was not."""

WEBHOOK_METHOD: Final = "Gotenberg-Webhook-Method"
"""The method the file is uploaded with; ``POST`` when it is left out."""

WEBHOOK_EXTRA_HTTP_HEADERS: Final = "Gotenberg-Webhook-Extra-Http-Headers"
"""Headers Gotenberg adds to both of its webhook requests, as a JSON object."""

_WEBHOOK_HEADERS: Final = (
    WEBHOOK_URL,
    WEBHOOK_EVENTS_URL,
    WEBHOOK_METHOD,
    WEBHOOK_EXTRA_HTTP_HEADERS,
)


@final
@dataclass(frozen=True, slots=True, eq=False)
class NamedWebhook:
    """A webhook named by configuration, held in the place of each of its headers until read.

    Attributes:
        name: The name the webhook is configured under.
        registry: Where it is read from.
    """

    name: str
    registry: WebhookConfigurationRegistryInterface


def check_delivery(headers: HeadersBag, *, to_webhook: bool) -> None:
    """Refuse a request asked for in a way Gotenberg would not answer it.

    Gotenberg answers a request naming a webhook with an acknowledgement and uploads the
    file there, and any other request with the file itself; it takes a webhook only with
    both its URLs. A webhook named by configuration names both.

    Args:
        headers: The headers of the request.
        to_webhook: Whether the request is to be answered later, at its webhook.

    Raises:
        InvalidBuilderConfigurationError: When a request for the file names a webhook, or a
            request for the webhook does not name both its URLs.
    """
    named = [headers.get(header) is not None for header in (WEBHOOK_URL, WEBHOOK_EVENTS_URL)]
    if to_webhook and not all(named):
        raise InvalidBuilderConfigurationError(
            "generate_async() has Gotenberg upload the file to a webhook, and the request names "
            "no webhook with both a URL for the file and one for its events: name it, or ask "
            "for the file itself with generate()"
        )
    if not to_webhook and any(named):
        raise InvalidBuilderConfigurationError(
            "The request names a webhook, so Gotenberg would upload the file there and answer "
            "here without it: send it with generate_async()"
        )


async def read_named_webhook(headers: HeadersBag) -> None:
    """Read the webhook named by configuration, and put it in the headers still naming it.

    A URL, a method or extra headers given after the webhook was named are kept: only the
    headers still holding its name are written, each in its place, or left out when the
    webhook has none.

    Raises:
        WebhookConfigurationError: When no webhook is configured under the name.
    """
    named = _named_in(headers)
    if named is None:
        return
    webhook = await named.registry.get(named.name)
    read: dict[str, object] = {
        WEBHOOK_URL: webhook.success_url,
        WEBHOOK_EVENTS_URL: webhook.events_url,
        WEBHOOK_METHOD: webhook.method,
        WEBHOOK_EXTRA_HTTP_HEADERS: dict(webhook.extra_http_headers) or None,
    }
    for header, value in read.items():
        if headers.get(header) is not named:
            continue
        if value is None:
            headers.unset(header)
        else:
            headers.set(header, value)


def refuse_unread_webhook(headers: HeadersBag) -> None:
    """Refuse to write out headers naming a webhook not read yet.

    Raises:
        InvalidBuilderConfigurationError: Naming the webhook, when it is not read yet.
    """
    named = _named_in(headers)
    if named is not None:
        raise InvalidBuilderConfigurationError(
            f"The webhook {named.name!r} is read from the configuration as the request goes "
            "out, so the request cannot be written out before: send it with generate_async()"
        )


def _named_in(headers: HeadersBag) -> NamedWebhook | None:
    """Return the webhook named by configuration a header still holds, if any."""
    for header in _WEBHOOK_HEADERS:
        held = headers.get(header)
        if isinstance(held, NamedWebhook):
            return held
    return None

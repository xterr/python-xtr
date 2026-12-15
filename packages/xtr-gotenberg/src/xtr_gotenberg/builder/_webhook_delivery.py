"""Whether a request is answered at a webhook: the headers naming one, and the check of them.

The webhook behaviour writes the headers; every builder reads them, since a request naming a
webhook is answered there, later, and can only be sent by ``generate_async()``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .headers_bag import HeadersBag

__all__ = [
    "WEBHOOK_EVENTS_URL",
    "WEBHOOK_EXTRA_HTTP_HEADERS",
    "WEBHOOK_METHOD",
    "WEBHOOK_URL",
    "check_delivery",
]

WEBHOOK_URL: Final = "Gotenberg-Webhook-Url"
"""Where Gotenberg uploads the file it made."""

WEBHOOK_EVENTS_URL: Final = "Gotenberg-Webhook-Events-Url"
"""Where Gotenberg posts whether the file was made, and why not when it was not."""

WEBHOOK_METHOD: Final = "Gotenberg-Webhook-Method"
"""The method the file is uploaded with; ``POST`` when it is left out."""

WEBHOOK_EXTRA_HTTP_HEADERS: Final = "Gotenberg-Webhook-Extra-Http-Headers"
"""Headers Gotenberg adds to both of its webhook requests, as a JSON object."""


def check_delivery(headers: HeadersBag, *, to_webhook: bool) -> None:
    """Refuse a request asked for in a way Gotenberg would not answer it.

    Gotenberg answers a request naming a webhook with an acknowledgement and uploads the
    file there, and any other request with the file itself; it takes a webhook only with
    both its URLs.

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

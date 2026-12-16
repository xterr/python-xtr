"""A webhook Gotenberg delivers a file to."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import KW_ONLY, dataclass, field
from typing import final

from xtr_gotenberg._url_masking import masked_urls
from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.stage._option_checks import is_http_url

__all__ = ["WebhookConfiguration"]


@final
@dataclass(frozen=True, slots=True)
class WebhookConfiguration:
    """Where Gotenberg delivers a file it makes later: the file to one URL, its events to another.

    Gotenberg answers a request naming a webhook at once, then uploads the file to
    ``success_url`` and posts whether it was made — and why not, when it was not — to
    ``events_url``. It takes a webhook only with both. The URLs travel in HTTP headers, so
    each is checked here to be one a header can carry and Gotenberg can reach.
    """

    success_url: str
    """Where the file is uploaded."""

    events_url: str
    """Where the ``webhook.success`` or ``webhook.error`` event is posted."""

    _: KW_ONLY

    method: HttpMethod | None = None
    """The method the file is uploaded with; Gotenberg's ``POST`` when left out."""

    extra_http_headers: Mapping[str, str] = field(default_factory=dict[str, str], repr=False)
    """Headers Gotenberg adds to both its requests — the credential the webhook asks for, so
    kept out of the ``repr``."""

    def __post_init__(self) -> None:
        """Refuse a URL Gotenberg refuses, or that no header can carry.

        The URL refused is named without the credential it may carry.

        Raises:
            WebhookConfigurationError: When either URL is not an absolute ``http`` or
                ``https`` URL written in ASCII, without a space or a control character.
        """
        for role, url in (("success", self.success_url), ("events", self.events_url)):
            if not (url.isascii() and url.isprintable() and " " not in url and is_http_url(url)):
                raise WebhookConfigurationError(
                    f"A webhook's {role} URL must be an absolute http:// or https:// URL, in "
                    f"ASCII without spaces, as an HTTP header carries it; "
                    f"{masked_urls(url)!r} given"
                )

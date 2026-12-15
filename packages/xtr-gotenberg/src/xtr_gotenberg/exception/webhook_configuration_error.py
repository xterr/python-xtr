"""A webhook a builder was asked to use is not configured, or not completely."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["WebhookConfigurationError"]


@final
class WebhookConfigurationError(GotenbergRuntimeError):
    """A webhook a builder was asked to use is not configured, or not completely.

    Gotenberg delivers a webhook only with both a URL for the result and a URL for its events;
    a named webhook the configuration does not hold, or one missing either URL, is refused
    before the request is sent.
    """

"""Gotenberg's acknowledgement of a request it answers later, through a webhook."""

from __future__ import annotations

from typing import Final, final, override

from .abstract_result import AbstractResult

__all__ = ["GotenbergAsyncResult"]

_NO_CONTENT: Final = 204


@final
class GotenbergAsyncResult(AbstractResult):
    """Gotenberg took the request on, and delivers the file itself to the webhook it names.

    An acknowledgement says the request was accepted, not that the file was made. Gotenberg
    only checks the webhook headers before it answers: a form it cannot read, a page that
    fails to load, a stage that fails are all found out afterwards, and reported to the
    webhook's events URL as a ``webhook.error`` event — never here. The ``Gotenberg-Trace``
    of the request is the ``correlationId`` those events carry.
    """

    async def ensure_accepted(self) -> None:
        """Check Gotenberg took the request on, and let go of its answer.

        An acknowledgement has no body anyone reads, so nothing else would let go of the
        connection it came through. A builder calls this before it hands the result back.

        Raises:
            ClientError: When Gotenberg answered with something else than its
                acknowledgement — the file itself, for a request naming no webhook.
        """
        async with self._response:
            self._ensure_status()

    @property
    @override
    def _expected_status(self) -> int:
        """The status Gotenberg acknowledges a request with."""
        return _NO_CONTENT

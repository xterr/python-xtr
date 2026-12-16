"""What every result is: an answer of Gotenberg's, checked when it is first read."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from types import TracebackType

    from xtr_http_client_contracts import HttpResponseInterface

__all__ = ["AbstractResult"]

_VERSION: Final = "Gotenberg-Version"

# The two answers that are sound and still not the one asked for, keyed by the status that
# came and the one expected: Gotenberg answers a request naming a webhook with 204 and
# delivers the file there, and any other request with the file itself.
_SENT_THE_OTHER_WAY: Final = {
    (204, 200): (
        ": the request names a webhook, so the file goes there and not here — send it with "
        "generate_async()"
    ),
    (200, 204): (
        ": the request names no webhook, so Gotenberg answered with the file itself — send "
        "it with generate()"
    ),
}


class AbstractResult(ABC):
    """An answer of Gotenberg's to one request, checked when it is first read.

    A builder hands its result back as soon as the answer starts to arrive, without looking
    at it. Whether the answer is the one the result stands for — a file, an acknowledgement,
    what a read route found — is checked the first time something is read off it, and an
    answer that is not is a :class:`ClientError` then.

    An answer holds the connection to Gotenberg it came through until it is read, and reading
    it lets go of it. One that is not to be read is let go of by :meth:`close`, or by using the
    result as an async context — ``async with await builder.generate() as result:`` — which
    closes it however the block ends.

    A subclass says which status its answer comes with in :attr:`_expected_status`, and calls
    :meth:`_ensure_status` before reading anything.
    """

    def __init__(self, response: HttpResponseInterface) -> None:
        """Hold the answer; nothing is read off it or checked yet.

        Args:
            response: What Gotenberg answered, its body not read.
        """
        self._response: HttpResponseInterface = response
        # Whether the one read the answer allows was taken, or given up by closing it.
        self._claimed: bool = False

    async def close(self) -> None:
        """Let go of an answer nobody took to read; nothing is read off it afterwards.

        What is left of it is abandoned, and the connection it came through is freed at once
        rather than when the result is collected. An answer a reader took — a file processed,
        read as chunks or passed on as a response — is that reader's to let go of, so a result
        passed on as a response may be closed before the response is sent. An answer read
        already, or closed, is left as it is.
        """
        if self._claimed:
            return
        self._claimed = True
        if self._response.get_body().is_readable():
            await self._response.cancel()

    async def __aenter__(self) -> Self:
        """Enter a block the result is closed on leaving.

        Returns:
            This result.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the result however the block ends.

        Args:
            exc_type: The class of the exception the block is leaving with, or ``None``.
            exc: That exception.
            traceback: Its traceback.
        """
        await self.close()

    def get_status_code(self) -> int:
        """Return the status Gotenberg answered with.

        Raises:
            ClientError: When it is not the status this result stands for.
        """
        self._ensure_status()

        return self._response.get_status_code()

    def get_gotenberg_version(self) -> Version | None:
        """Return the release the Gotenberg server says it runs.

        Returns:
            The release named by the ``Gotenberg-Version`` header, or ``None`` when the
            answer carries none — it came through something that is not Gotenberg.

        Raises:
            ClientError: When the answer is not the one this result stands for.
            VersionCompatibilityError: When the header does not hold a version.
        """
        self._ensure_status()
        if not self._response.has_header(_VERSION):
            return None

        return Version.parse(self._response.get_header_line(_VERSION).strip())

    @property
    @abstractmethod
    def _expected_status(self) -> int:
        """The status Gotenberg answers with when it did what this result stands for."""

    def _ensure_status(self) -> None:
        """Refuse an answer that is not the one this result stands for.

        Raises:
            ClientError: Naming the status that came and the one expected.
        """
        status, expected = self._response.get_status_code(), self._expected_status
        if status != expected:
            raise ClientError(
                f"Gotenberg answered with HTTP {status} where HTTP {expected} was expected"
                f"{_SENT_THE_OTHER_WAY.get((status, expected), '')}."
            )

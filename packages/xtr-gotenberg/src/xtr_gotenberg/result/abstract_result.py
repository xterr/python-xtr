"""What every result is: an answer of Gotenberg's, checked when it is first read."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Final

from xtr_gotenberg.exception import ClientError
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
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

    A subclass says which status its answer comes with in :attr:`_expected_status`, and calls
    :meth:`_ensure_status` before reading anything.
    """

    def __init__(self, response: HttpResponseInterface) -> None:
        """Hold the answer; nothing is read off it or checked yet.

        Args:
            response: What Gotenberg answered, its body not read.
        """
        self._response: HttpResponseInterface = response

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

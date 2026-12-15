"""What a read route found in the files it was sent."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from .abstract_result import AbstractResult

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

__all__ = ["GotenbergJsonResult"]

_OK: Final = 200


@final
class GotenbergJsonResult(AbstractResult):
    """What Gotenberg read out of each file: its pages, its metadata, its bookmarks, its form.

    A read route makes no file. It answers with one JSON object keyed by the name of each
    file it was sent, holding what it found there — whose shape is the route's, and is
    handed over as Gotenberg wrote it.
    """

    def __init__(self, response: HttpResponseInterface) -> None:
        """Hold the answer; none of it is read yet.

        Args:
            response: What Gotenberg answered, its body not read.
        """
        super().__init__(response)
        self._found: dict[str, object] | None = None

    async def json(self) -> dict[str, object]:
        """Read the answer and return what Gotenberg found, by the name of each file.

        The answer is read once, then let go of; asking again returns what was read.

        Returns:
            What the route found in each file, under the name of that file.

        Raises:
            ClientError: When the answer is not the one a read route gives.
            xtr_http_client_contracts.exception.DecodingError: When the answer is not a JSON
                object.
            xtr_http_client_contracts.exception.TransportError: When the transfer breaks.
        """
        if self._found is None:
            async with self._response:
                self._ensure_status()
                self._found = await self._response.to_array(throw=False)

        return self._found

    @property
    @override
    def _expected_status(self) -> int:
        """The status a read route answers with."""
        return _OK

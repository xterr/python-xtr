"""A Gotenberg client that sends nothing, records every request, and checks what they held."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_gotenberg.builder._webhook_delivery import WEBHOOK_EVENTS_URL, WEBHOOK_URL
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.value_object.health_status import HealthStatus
from xtr_gotenberg.version import version_policy

from ._answers import AnsweredFile, acknowledgement
from ._failure import fail
from ._recorded_parts import recorded_parts
from .recorded_call import RecordedCall

if TYPE_CHECKING:
    import os
    from collections.abc import Sequence

    from xtr_http_client_contracts import HttpResponseInterface

    from xtr_gotenberg.builder import Payload
    from xtr_gotenberg.value_object.version import Version

__all__ = ["GotenbergClientAsserter"]

# Small enough to read in a failure, and a PDF by its first bytes.
_DOCUMENT: Final = b"%PDF-1.7\n%%EOF\n"
_DOCUMENT_NAME: Final = "document.pdf"


@final
class GotenbergClientAsserter(GotenbergClientInterface):
    """Stands in for the Gotenberg client: records each request, and answers with a file.

    Given to a builder — or put in the place of the application's Gotenberg client — it
    sends nothing, and keeps each request as a :class:`RecordedCall`: its route, its headers
    and the parts of its form as the wire carries them, every file read whole. A file is
    read as the HTTP client reads it, so an async iterable is used up and a path naming no
    file is refused, as when the request is really sent.

    Every request is answered as Gotenberg answers it: one naming a webhook with an
    acknowledgement, any other with the file the asserter was given, read once and kept
    nowhere. The server it stands for is up, and runs the release this library is built
    against.

    Each check raises an :class:`AssertionError` with a diff of what was recorded; those
    reading a request read the last one, and :meth:`get_calls` gives any other to check::

        asserter = GotenbergClientAsserter()
        await gotenberg.pdf().merge().files(first, second).generate()

        asserter.assert_endpoint_called("forms/pdf/merge")
        asserter.assert_file_part_present("files", "first.pdf")

    Nothing here needs a test framework.
    """

    __slots__ = ("_answered", "_calls")

    def __init__(
        self,
        content: bytes | os.PathLike[str] = _DOCUMENT,
        file_name: str = _DOCUMENT_NAME,
        content_type: str | None = None,
    ) -> None:
        """Answer every request with one file; nothing is recorded yet.

        Args:
            content: The bytes of the file, or the path of a file to read them from now.
            file_name: The name Gotenberg gives the file.
            content_type: Its type; ``None`` takes the one its name suggests.
        """
        self._answered: AnsweredFile = AnsweredFile.of(content, file_name, content_type)
        self._calls: list[RecordedCall] = []

    @override
    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        """Record the request, and answer it as Gotenberg would.

        Args:
            endpoint: The route, relative to the server: ``forms/pdf/merge``.
            payload: The form fields, the files and the headers to send.

        Returns:
            An acknowledgement when the request names a webhook — both its URLs, as
            Gotenberg takes one — and the file otherwise, its body not read yet.

        Raises:
            InvalidArgumentError: When a file's path names no file to read; nothing is
                recorded then, as nothing would have been sent.
        """
        parts = await recorded_parts(payload.body)
        self._calls.append(RecordedCall(endpoint, dict(payload.headers), parts))
        if WEBHOOK_URL in payload.headers and WEBHOOK_EVENTS_URL in payload.headers:
            return acknowledgement()

        return self._answered.response()

    @override
    async def health(self) -> HealthStatus:
        """Report the server up, as it is while every engine is."""
        return HealthStatus(up=True, details={})

    @override
    async def version(self) -> Version:
        """Report the release this library is built against."""
        return version_policy.PINNED

    def get_calls(self) -> Sequence[RecordedCall]:
        """Return every request recorded, in the order they were made."""
        return tuple(self._calls)

    def assert_endpoint_called(self, endpoint: str) -> None:
        """Check a request was sent to ``endpoint``, such as ``forms/pdf/merge``.

        Raises:
            AssertionError: When none was.
        """
        called = [call.endpoint for call in self._calls]
        if endpoint not in called:
            fail(f'Gotenberg was called at "{endpoint}"', called, [*called, endpoint])

    def assert_form_field_equals(self, name: str, expected_value: str) -> None:
        """Check the last request sent the form field ``name`` holding ``expected_value``.

        Raises:
            AssertionError: When it held anything else, was not sent, or no request was.
        """
        self._last_call().assert_form_field_equals(name, expected_value)

    def assert_file_part_present(self, name: str, file_name: str) -> None:
        """Check the last request sent a file named ``file_name`` under the field ``name``.

        Raises:
            AssertionError: When it sent none, or no request was sent.
        """
        self._last_call().assert_file_part_present(name, file_name)

    def assert_header_equals(self, name: str, expected_value: str) -> None:
        """Check the last request sent the header ``name`` holding ``expected_value``.

        Raises:
            AssertionError: When it held anything else, was not sent, or no request was.
        """
        self._last_call().assert_header_equals(name, expected_value)

    def _last_call(self) -> RecordedCall:
        """Return the last request recorded.

        Raises:
            AssertionError: When Gotenberg was never called.
        """
        if not self._calls:
            raise AssertionError("Failed asserting that Gotenberg was called: it was never called.")

        return self._calls[-1]

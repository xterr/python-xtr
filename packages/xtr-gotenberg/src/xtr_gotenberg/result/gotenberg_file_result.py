"""The file Gotenberg answered a request with."""

from __future__ import annotations

from contextlib import aclosing
from typing import TYPE_CHECKING, Final, final, override

from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import ProcessorError
from xtr_gotenberg.processor import NullProcessor

from ._chunk_stream import ChunkStream
from ._content_disposition import disposition_header, file_name_in
from .abstract_result import AbstractResult

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from starlette.responses import Response
    from xtr_http_client_contracts import HttpResponseInterface
    from xtr_http_kernel.bridge import StarletteHttpFactoryInterface

    from xtr_gotenberg.processor import ProcessorInterface

__all__ = ["GotenbergFileResult"]

_OK: Final = 200
_CHUNK_SIZE: Final = 64 * 1024

_CONTENT_DISPOSITION: Final = "Content-Disposition"
_CONTENT_ENCODING: Final = "Content-Encoding"
_CONTENT_LENGTH: Final = "content-length"

# The only headers of Gotenberg's a controller passes on: what the file is, how long it is,
# and which of Gotenberg's calls made it. Anything else stays behind, whatever Gotenberg — or
# what stands in front of it — adds: what held for the connection to Gotenberg alone, what the
# server answering stamps itself, what offers what this response cannot do (a range, a date to
# revalidate against), and Gotenberg's own tracing.
_PASSED_ON: Final = frozenset(
    {"content-type", _CONTENT_LENGTH, "gotenberg-trace", "gotenberg-version"}
)
# What says a body was not encoded at all, which is the one whose length holds once decoded.
_NOT_ENCODED: Final = frozenset({"", "identity"})


@final
class GotenbergFileResult(AbstractResult):
    """The file Gotenberg made, still arriving: a PDF, an image, a text or an archive of them.

    The file is not read when the result is handed back. It is read once, as it arrives, by
    one of three readers — and held by none of them:

    - :meth:`process` hands it to the processor the builder was given;
    - :meth:`chunks` hands it out a chunk at a time;
    - :meth:`to_response` passes it on as the response of a controller.

    The answer holds a connection to Gotenberg until the file has been read, so a result is
    always read or closed: a file nobody wants is closed — or used as an async context, which
    closes it on leaving — and what is left of it abandoned. Each reader lets go of the answer
    when it is done, however it ends; closing a result a reader took does nothing more.

    What Gotenberg says of the file — its name, its type, its size — is in the headers, and
    can be read at any time.
    """

    def __init__(
        self,
        response: HttpResponseInterface,
        processor: ProcessorInterface[object] | None = None,
        disposition: Disposition = Disposition.INLINE,
    ) -> None:
        """Hold the answer; none of the file is read yet.

        Args:
            response: What Gotenberg answered, its body not read.
            processor: What :meth:`process` hands the file to. ``None`` reads the file and
                makes nothing of it.
            disposition: Whether a browser the file is passed on to shows it or saves it.
        """
        super().__init__(response)
        self._processor: ProcessorInterface[object] = (
            NullProcessor() if processor is None else processor
        )
        self._disposition: Disposition = disposition

    async def process(self) -> object:
        """Hand the file to the processor and return what it made of it.

        Returns:
            What the processor makes: a path, the bytes, a location in a storage — and
            ``None`` when the builder was given no processor.

        Raises:
            ProcessorError: When the file was already read, or the processor could not take
                it.
            ClientError: When the answer is not a file.
            xtr_http_client_contracts.exception.TransportError: When the transfer breaks.
        """
        self._claim()
        async with self._response:
            self._ensure_status()
            async with aclosing(self._arriving()) as chunks:
                return await self._processor.process(self.get_file_name(), chunks)

    def chunks(self) -> AsyncGenerator[bytes]:
        """Hand the file out a chunk at a time, in the order it arrives.

        The answer is let go of once the last chunk was read. A reader that stops before
        closes what it was handed — ``async with contextlib.aclosing(result.chunks())`` —
        so the connection is not held until the chunks are collected.

        Returns:
            The file. Reading it raises :class:`ClientError` when the answer is not a file.

        Raises:
            ProcessorError: When the file was already read.
        """
        self._claim()

        return self._released_once_read()

    def get_file_name(self) -> str | None:
        """Return the name Gotenberg gave the file.

        The name the builder asked for with the extension of what was made — ``report.pdf``,
        ``report.zip`` — or one of Gotenberg's own when the builder asked for none.

        Returns:
            The name in the ``Content-Disposition`` header, or ``None`` when it names none.

        Raises:
            ClientError: When the answer is not a file.
        """
        self._ensure_status()

        return file_name_in(self._response.get_header_line(_CONTENT_DISPOSITION))

    def get_content_type(self) -> str | None:
        """Return what kind of file Gotenberg says it made, as the ``Content-Type`` header.

        Not always a PDF: a screenshot is an image, several files come as one ZIP archive.

        Raises:
            ClientError: When the answer is not a file.
        """
        self._ensure_status()

        return self._response.get_header_line("Content-Type") or None

    def get_content_length(self) -> int | None:
        """Return the size of the file in bytes, when Gotenberg announced it.

        Raises:
            ClientError: When the answer is not a file.
        """
        self._ensure_status()
        announced = self._response.get_header_line("Content-Length").strip()

        return int(announced) if announced.isdecimal() else None

    async def to_response(self, factory: StarletteHttpFactoryInterface) -> Response:
        """Pass the file on as the response of a controller, while it arrives.

        The response goes out a chunk at a time and is never held whole. Of Gotenberg's
        headers it carries the file's ``Content-Type``; its ``Content-Length``, when Gotenberg
        announced one and the body was not encoded on the way — the HTTP client decodes it;
        and ``Gotenberg-Trace`` and ``Gotenberg-Version``, which say which call made it. No
        other header of Gotenberg's is passed on. It adds a ``Content-Disposition`` saying
        whether a browser shows the file or saves it, as the builder asked, under the name
        Gotenberg gave it; and ``X-Accel-Buffering: no``, so a proxy in front of the
        application passes the chunks on as they come rather than hold them back.

        The answer is let go of once the response was sent, and as soon as the client stops
        reading it. A response that is made and never sent holds the answer: send it.

        Args:
            factory: The service of xtr-http-kernel that turns a message into a response the
                web framework sends.

        Returns:
            The response to return from the controller.

        Raises:
            ProcessorError: When the file was already read.
            ClientError: When the answer is not a file.
        """
        chunks = self.chunks()
        try:
            message = self._passed_on().with_body(ChunkStream(chunks))

            return await factory.create_response(message, streamed=True)
        except BaseException:
            # No response will read the file now, so nothing else lets go of the answer.
            await self._response.cancel()
            raise

    @property
    @override
    def _expected_status(self) -> int:
        """The status a file comes with."""
        return _OK

    def _claim(self) -> None:
        """Take the one read the file allows.

        Raises:
            ProcessorError: When it was taken already, or the result was closed.
        """
        if self._claimed:
            raise ProcessorError(
                "The file can be read once: it was processed, read as chunks or passed on as "
                "a response already, or the result was closed. None of it is kept to be read "
                "again."
            )
        self._claimed = True

    async def _arriving(self) -> AsyncGenerator[bytes]:
        """The file as it arrives, for a reader that lets go of the answer itself."""
        body = self._response.get_body()
        while chunk := await body.read(_CHUNK_SIZE):
            yield chunk

    async def _released_once_read(self) -> AsyncGenerator[bytes]:
        """The file as it arrives, the answer let go of however the reading ends."""
        async with self._response:
            self._ensure_status()
            async with aclosing(self._arriving()) as chunks:
                async for chunk in chunks:
                    yield chunk

    def _passed_on(self) -> HttpResponseInterface:
        """The answer as a controller passes it on: Gotenberg's headers, set right for a browser."""
        message = self._response
        # The HTTP client hands the body over decoded, so the length Gotenberg announced holds
        # for what goes out only when the body was not encoded on the way.
        encoded = message.get_header_line(_CONTENT_ENCODING).strip().lower() not in _NOT_ENCODED
        for name in list(message.get_headers()):
            lowered = name.lower()
            if lowered not in _PASSED_ON or (encoded and lowered == _CONTENT_LENGTH):
                message = message.without_header(name)

        return message.with_header(
            _CONTENT_DISPOSITION, disposition_header(self._disposition, self.get_file_name())
        ).with_header("X-Accel-Buffering", "no")

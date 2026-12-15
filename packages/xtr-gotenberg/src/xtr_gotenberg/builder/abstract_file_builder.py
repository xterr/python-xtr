"""What every builder of a route making a file shares: its name, and the results it hands back."""

from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, Final, Self, override

from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.result import GotenbergAsyncResult, GotenbergFileResult

from .abstract_builder import AbstractBuilder

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.processor import ProcessorInterface
    from xtr_gotenberg.version import CheckedVersionFetcher

__all__ = ["AbstractFileBuilder"]

_OUTPUT_FILENAME: Final = "Gotenberg-Output-Filename"

# What Gotenberg ends the name of a file it makes with, whatever the name it was given ends
# with: "report.pdf" comes back as "report.pdf.pdf".
_WRITTEN_EXTENSIONS: Final = frozenset({"pdf", "png", "jpeg", "jpg", "webp", "zip", "txt", "md"})


# Abstract through its metaclass, as the builder it derives from is: a behaviour mixed in
# puts ``ABC`` among its bases where this class could not have it.
class AbstractFileBuilder(
    AbstractBuilder[GotenbergFileResult, GotenbergAsyncResult], metaclass=ABCMeta
):
    """A builder of a route that answers with a file: a conversion, a screenshot, an operation.

    :meth:`generate` hands back the file as a :class:`GotenbergFileResult`, read by the
    :meth:`processor` the builder was given and passed on to a browser as :meth:`file_name`
    said. :meth:`generate_async` hands back Gotenberg's acknowledgement, a
    :class:`GotenbergAsyncResult`, once Gotenberg gave it.

    A subclass still names its route and declares its options.
    """

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with nothing to send, the file named by Gotenberg and shown by a browser.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._disposition: Disposition = Disposition.INLINE
        self._processor: ProcessorInterface[object] | None = None

    def file_name(self, name: str, disposition: Disposition = Disposition.INLINE) -> Self:
        """Name the file Gotenberg makes, and say how a browser is to receive it.

        Gotenberg ends the name with the extension of what it made — ``.pdf``, ``.png``,
        ``.zip`` — even when the name already has it. One such extension is therefore
        dropped here: ``report.pdf`` and ``report`` both give ``report.pdf``. Any other dot
        is part of the name: ``report.final`` gives ``report.final.pdf``.

        The name travels in an HTTP header, which the HTTP client writes in ASCII only, and
        which holds no control character — a line break would end it — and neither starts
        nor ends with a space. A name breaking any of these rules is therefore refused here,
        rather than fail when the request is sent, and is never rewritten into a name nobody
        asked for.

        Args:
            name: The name of the file, in ASCII, with or without its extension.
            disposition: Whether a browser the file is passed on to shows it or saves it.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``name`` holds no name, a character that
                is not ASCII or a control character, or would be sent with a space at
                either end.
        """
        if not name.isascii():
            held = ", ".join(
                f"'{character}'" for character in dict.fromkeys(name) if not character.isascii()
            )
            raise InvalidBuilderConfigurationError(
                "A file name is sent to Gotenberg in an HTTP header, which the HTTP client "
                f"writes in ASCII only: '{name}' holds {held}. Give the file an ASCII name"
            )
        controls = [character for character in dict.fromkeys(name) if not character.isprintable()]
        if controls:
            raise InvalidBuilderConfigurationError(
                "A file name is sent to Gotenberg in an HTTP header, which cannot hold a control "
                f"character: {name!r} holds {', '.join(map(repr, controls))}"
            )
        stem, _, extension = name.rpartition(".")
        kept = stem if stem and extension.lower() in _WRITTEN_EXTENSIONS else name
        if not kept.strip():
            raise InvalidBuilderConfigurationError(
                f"A file name has to hold a name, such as 'report'; '{name}' given"
            )
        if kept != kept.strip():
            raise InvalidBuilderConfigurationError(
                "A file name is sent to Gotenberg in an HTTP header, which cannot start or end "
                f"with a space: {name!r} would be sent as {kept!r}"
            )
        self.get_headers_bag().set(_OUTPUT_FILENAME, kept)
        self._disposition = disposition
        return self

    def processor(self, processor: ProcessorInterface[object]) -> Self:
        """Say what is made of the file once Gotenberg answers with it.

        Args:
            processor: What reads the file as it arrives.

        Returns:
            This builder.
        """
        self._processor = processor
        return self

    @override
    async def generate_async(self) -> GotenbergAsyncResult:
        """Send the request for Gotenberg to answer later, to the webhook the builder names.

        Gotenberg acknowledges the request at once and delivers the file itself. Only the
        webhook headers are checked before it does: what is wrong with the form or the
        files is reported to the webhook's events URL, never here.

        Returns:
            Gotenberg's acknowledgement.

        Raises:
            ClientError: When Gotenberg answered with something else than its
                acknowledgement — a 400 for a webhook header it cannot read, the file
                itself from a server that ignored the webhook.
            InvalidBuilderConfigurationError: When the request names no webhook, both its
                URLs, or holds a value that cannot be sent.
            MissingRequiredFieldError: When the request lacks what its route needs.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
            VersionCompatibilityError: When the server is older than this library talks to.
                Nothing is sent in any of these four cases.
        """
        result = await super().generate_async()
        # An acknowledgement has no body to read: checked and let go of here, it does not
        # hold the connection it came through.
        await result.ensure_accepted()

        return result

    @override
    def _file_result(self, response: HttpResponseInterface) -> GotenbergFileResult:
        """Make of ``response`` the file it carries, read by the builder's processor."""
        return GotenbergFileResult(response, self._processor, self._disposition)

    @override
    def _async_result(self, response: HttpResponseInterface) -> GotenbergAsyncResult:
        """Make of ``response`` Gotenberg's acknowledgement."""
        return GotenbergAsyncResult(response)

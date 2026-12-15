"""What every builder shares: collecting one request, and sending it when asked for a document."""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from typing import TYPE_CHECKING, Final, Self, override

from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._registry import registry_of
from ._webhook_delivery import check_delivery
from .body_bag import BodyBag
from .builder_interface import BuilderInterface
from .headers_bag import HeadersBag
from .payload import Payload

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from xtr_http_client_contracts import HttpResponseInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.processor import ProcessorInterface
    from xtr_gotenberg.version import CheckedVersionFetcher

    from ._bag import Bag
    from ._registry import Normalizer
    from .configuration_node import ConfigurationNode

__all__ = ["AbstractBuilder"]

_OUTPUT_FILENAME: Final = "Gotenberg-Output-Filename"
_TRACE: Final = "Gotenberg-Trace"

# What Gotenberg ends the name of a file it makes with, whatever the name it was given ends
# with: "report.pdf" comes back as "report.pdf.pdf".
_WRITTEN_EXTENSIONS: Final = frozenset({"pdf", "png", "jpeg", "jpg", "webp", "zip", "txt", "md"})


# Abstract through its metaclass, not through an ``ABC`` base: a class with type parameters
# puts ``ABC`` before ``Generic`` in its bases, where a behaviour mixed in — a
# ``BuilderInterface`` and an ``ABC`` — has them the other way round, and no class could
# then derive from both.
class AbstractBuilder[FileResultT, AsyncResultT](BuilderInterface, metaclass=ABCMeta):
    """Collects what one request sends, and sends it when a document is asked for.

    A builder is made for one document. Its setters only write to its two bags: nothing is
    read, rendered, checked against the server or sent before :meth:`generate` or
    :meth:`generate_async`, so making and setting up a builder costs nothing.

    The builder says *what* is sent: a route and a :class:`Payload`. *How* it is sent — as
    ``multipart/form-data`` whatever the form holds, the answer read once and kept nowhere,
    the bodies left out of traces — is the :class:`GotenbergClientInterface`'s.

    A subclass names its route in :attr:`_endpoint` and declares its options with the
    :mod:`xtr_gotenberg.decorator` decorators. It may refuse an incomplete request in
    :meth:`_validate` and finish in :meth:`_prepare` what a setter could not do without
    waiting. :meth:`_file_result` and :meth:`_async_result` say what is made of the answer:
    ``FileResultT`` is what :meth:`generate` hands back, ``AsyncResultT`` what
    :meth:`generate_async` does.
    """

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with nothing to send.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to. A checked fetcher, shared by every builder, so a dated
                server is reported once rather than once per document.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        self._client: GotenbergClientInterface = client
        self._version_fetcher: CheckedVersionFetcher = version_fetcher
        self._logger: LoggerInterface | None = logger
        self._body_bag: BodyBag = BodyBag()
        self._headers_bag: HeadersBag = HeadersBag()
        self._disposition: Disposition = Disposition.INLINE
        self._processor: ProcessorInterface[object] | None = None

    @classmethod
    def configuration_nodes(cls) -> Mapping[str, ConfigurationNode]:
        """Return the options of this builder an application may configure, by name.

        Returns:
            One node per setter declared with ``configuration_node``, on this class, its
            parents and its mixins.

        Raises:
            LogicError: When such a setter cannot be given one configured value.
        """
        return registry_of(cls).configuration_nodes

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
        self._headers_bag.set(_OUTPUT_FILENAME, kept)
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

    def trace(self, correlation_id: str) -> Self:
        """Name the request, so Gotenberg's logs and its answer carry that name.

        Args:
            correlation_id: What to find the request by, such as the id of the request the
                application itself is answering.

        Returns:
            This builder.
        """
        self._headers_bag.set(_TRACE, correlation_id)
        return self

    @override
    def get_body_bag(self) -> BodyBag:
        """Return the form fields and files collected so far, to read or to add to."""
        return self._body_bag

    @override
    def get_headers_bag(self) -> HeadersBag:
        """Return the headers collected so far, to read or to add to."""
        return self._headers_bag

    def build_payload(self) -> Payload:
        """Write out what the bags hold as the form and the headers of a request.

        Each field and header goes through the normalizer the class declares for it, and as
        it is when there is none, in the order they were set.

        Returns:
            The payload to send. Nothing is sent, and the builder is left as it was.

        Raises:
            InvalidBuilderConfigurationError: When a value is of a kind that cannot be sent.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
        """
        registry = registry_of(type(self))

        return Payload.create(
            self._normalized(self._body_bag, registry.payload_normalizers),
            self._normalized(self._headers_bag, registry.header_normalizers),
        )

    async def generate(self) -> FileResultT:
        """Send the request and return its answer, the file not read yet.

        Returns:
            What this builder makes of Gotenberg's answer.

        Raises:
            InvalidBuilderConfigurationError: When the request names a webhook — Gotenberg
                would deliver the file there, and answer here with none — or holds a value
                that cannot be sent.
            MissingRequiredFieldError: When the request lacks what its route needs.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
            VersionCompatibilityError: When the server is older than this library talks to.
                Nothing is sent in any of these cases.
        """
        return self._file_result(await self._send(to_webhook=False))

    async def generate_async(self) -> AsyncResultT:
        """Send the request for Gotenberg to answer later, to the webhook the builder names.

        Gotenberg acknowledges the request at once and delivers the file itself, so what
        comes back says the request was accepted, not that the file was made.

        Returns:
            What this builder makes of Gotenberg's acknowledgement.

        Raises:
            InvalidBuilderConfigurationError: When the request does not name a webhook, both
                its URLs — Gotenberg would answer with the file itself — or holds a value
                that cannot be sent.
            MissingRequiredFieldError: When the request lacks what its route needs.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
            VersionCompatibilityError: When the server is older than this library talks to.
                Nothing is sent in any of these cases.
        """
        return self._async_result(await self._send(to_webhook=True))

    @property
    @abstractmethod
    def _endpoint(self) -> str:
        """The route the request goes to, relative to the server: ``forms/pdf/merge``."""

    async def _prepare(self) -> None:
        """Finish what a setter could not do without waiting, before the request is checked.

        Called first by :meth:`generate` and :meth:`generate_async`, so what it writes to
        the bags is checked and sent like the rest. Nothing by default.
        """

    def _validate(self) -> None:
        """Refuse a request missing what its route needs, before anything is sent.

        Nothing by default.

        Raises:
            MissingRequiredFieldError: Naming what is missing.
        """

    @abstractmethod
    def _file_result(self, response: HttpResponseInterface) -> FileResultT:
        """Make of ``response`` what :meth:`generate` hands back; its body is not read yet."""

    @abstractmethod
    def _async_result(self, response: HttpResponseInterface) -> AsyncResultT:
        """Make of ``response`` what :meth:`generate_async` hands back."""

    async def _send(self, *, to_webhook: bool) -> HttpResponseInterface:
        """Put the request together, check the server can take it, and send it.

        Args:
            to_webhook: Whether the request is to be answered later, at its webhook; checked
                first, before anything is prepared.
        """
        check_delivery(self._headers_bag, to_webhook=to_webhook)
        await self._prepare()
        self._validate()
        payload = self.build_payload()
        # Asked for last, so a request that cannot be made never costs one to the server;
        # the fetcher refuses a server this library cannot talk to.
        _ = await self._version_fetcher.get()

        return await self._client.call(self._endpoint, payload)

    def _normalized(
        self, bag: Bag, normalizers: Mapping[str, Normalizer]
    ) -> Iterator[tuple[str, object]]:
        """Produce what each value of ``bag`` is sent as, in order."""
        for name, value in bag.all().items():
            normalizer = normalizers.get(name)
            if normalizer is None:
                yield name, value
            else:
                yield from normalizer(self, name, value)

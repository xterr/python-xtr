"""What every builder shares: collecting one request, and sending it when asked for a document."""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from typing import TYPE_CHECKING, Final, Self, override

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._control_characters import control_characters
from ._registry import registry_of
from ._webhook_delivery import check_delivery, read_named_webhook, refuse_unread_webhook
from .body_bag import BodyBag
from .builder_interface import BuilderInterface
from .headers_bag import HeadersBag
from .payload import Payload

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from xtr_http_client_contracts import HttpResponseInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher

    from ._bag import Bag
    from ._registry import Normalizer
    from .configuration_node import ConfigurationNode

__all__ = ["AbstractBuilder"]

_TRACE: Final = "Gotenberg-Trace"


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

    def trace(self, correlation_id: str) -> Self:
        """Name the request, so Gotenberg's logs and its answer carry that name.

        Args:
            correlation_id: What to find the request by, such as the id of the request the
                application itself is answering. It travels in an HTTP header, so in ASCII:
                anything else is refused when the document is asked for. A control
                character, which would end the header, is refused here.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``correlation_id`` holds a control
                character: a line break, a tab, NUL or DEL. The trace given before is then
                kept.
        """
        held = control_characters(correlation_id)
        if held:
            raise InvalidBuilderConfigurationError(
                f"A trace is sent to Gotenberg in the '{_TRACE}' HTTP header, which cannot hold "
                f"a control character: {correlation_id!r} holds {', '.join(map(repr, held))}"
            )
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
            InvalidBuilderConfigurationError: When a value is of a kind that cannot be sent,
                or the builder names a configured webhook, which is read only as the request
                goes out.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
        """
        refuse_unread_webhook(self._headers_bag)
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
        comes back says the request was accepted, not that the file was made. A webhook named
        by configuration is read first, from the registry the builder was given.

        Returns:
            What this builder makes of Gotenberg's acknowledgement.

        Raises:
            InvalidBuilderConfigurationError: When the request does not name a webhook, both
                its URLs — Gotenberg would answer with the file itself — or holds a value
                that cannot be sent.
            WebhookConfigurationError: When no webhook is configured under the name given.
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
        await read_named_webhook(self._headers_bag)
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

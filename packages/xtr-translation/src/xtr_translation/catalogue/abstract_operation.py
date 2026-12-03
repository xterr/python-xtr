"""The shared half of every operation comparing a source catalogue with a target one."""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from typing import TYPE_CHECKING, Final, Literal, cast, override

from xtr_translation.catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from xtr_translation.exception import InvalidArgumentError, LogicError
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.metadata_aware_interface import MetadataAwareInterface

from .operation_interface import OperationInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["AbstractOperation", "Batch"]

#: Which messages of a domain an operation found: all those valid once it ran, the new ones, or
#: the obsolete ones.
type Batch = Literal["all", "new", "obsolete"]

_BATCHES: Final[frozenset[str]] = frozenset({"all", "new", "obsolete"})


class AbstractOperation(OperationInterface, metaclass=ABCMeta):
    """Runs an operation one domain at a time, the first time that domain is asked about.

    A subclass decides, in :meth:`_process_domain`, which messages of a domain are valid, new
    and obsolete, and adds the valid ones to the result. A message keeps the bucket — ICU or
    plain — and the metadata it had in the catalogue it was taken from.

    Raises:
        LogicError: If the two catalogues are of different locales.
    """

    __slots__: tuple[str, ...] = ("_domains", "_messages", "_result", "_source", "_target")

    #: Every message valid once the operation ran.
    ALL_BATCH: Final = "all"
    #: The messages the source lacked.
    NEW_BATCH: Final = "new"
    #: The messages the source had and the operation dropped.
    OBSOLETE_BATCH: Final = "obsolete"

    def __init__(
        self, source: MessageCatalogueInterface, target: MessageCatalogueInterface
    ) -> None:
        """Compare ``source`` with ``target``; nothing is computed until asked for.

        Args:
            source: The catalogue the operation starts from.
            target: The catalogue it is compared with.

        Raises:
            LogicError: If the two catalogues are of different locales.
        """
        if source.get_locale() != target.get_locale():
            msg = "Operated catalogues must belong to the same locale."
            raise LogicError(msg)
        self._source: MessageCatalogueInterface = source
        self._target: MessageCatalogueInterface = target
        self._result: MessageCatalogue = MessageCatalogue(source.get_locale())
        # Per domain processed so far, its messages of each batch.
        self._messages: dict[str, dict[Batch, dict[str, str]]] = {}
        self._domains: list[str] | None = None

    @override
    def get_domains(self) -> list[str]:
        if self._domains is None:
            domains: dict[str, None] = {}
            for catalogue in (self._source, self._target):
                for domain in catalogue.get_domains():
                    domains[domain] = None
                    if catalogue.all(domain + INTL_DOMAIN_SUFFIX):
                        domains[domain + INTL_DOMAIN_SUFFIX] = None
            self._domains = list(domains)
        return list(self._domains)

    @override
    def get_messages(self, domain: str) -> dict[str, str]:
        return self._batch(domain, self.ALL_BATCH)

    @override
    def get_new_messages(self, domain: str) -> dict[str, str]:
        return self._batch(domain, self.NEW_BATCH)

    @override
    def get_obsolete_messages(self, domain: str) -> dict[str, str]:
        return self._batch(domain, self.OBSOLETE_BATCH)

    @override
    def get_result(self) -> MessageCatalogue:
        for domain in self.get_domains():
            if domain not in self._messages:
                self._process_domain(domain)
        return self._result

    def move_messages_to_intl_domains_if_possible(self, batch: Batch = ALL_BATCH) -> None:
        """Move the messages of ``batch`` into the ICU bucket of their domain in the result.

        A domain is left as it is when the batch holds none of its messages, or when the
        source writes that domain only in plain messages: its translators did not use ICU
        there, so the result should not start to.

        Args:
            batch: Which of the domain's messages to move.

        Raises:
            InvalidArgumentError: If ``batch`` is not one of the three batches.
        """
        if batch not in _BATCHES:
            msg = f'The batch must be one of "all", "new", "obsolete", not "{batch}".'
            raise InvalidArgumentError(msg)
        for domain in self.get_domains():
            intl_domain = domain + INTL_DOMAIN_SUFFIX
            messages = self._batch(domain, batch)
            if not messages or (not self._source.all(intl_domain) and self._source.all(domain)):
                continue
            result = self.get_result()
            intl_messages = result.all(intl_domain)
            plain_messages = result.all(domain)
            result.replace(
                {key: value for key, value in messages.items() if key not in plain_messages},
                domain,
            )
            result.replace(
                intl_messages
                | {key: value for key, value in messages.items() if key not in intl_messages},
                intl_domain,
            )
            for key, value in _entries(result.get_catalogue_metadata("", domain)).items():
                if result.get_catalogue_metadata(key, intl_domain) is None:
                    result.set_catalogue_metadata(key, value, intl_domain)

    @abstractmethod
    def _process_domain(self, domain: str) -> None:
        """Work out the batches of ``domain``, store them, and add its valid messages to the result.

        Args:
            domain: One of :meth:`get_domains`.
        """

    def _adopt_target_catalogue_metadata(self, domain: str) -> None:
        """Give the result the target's metadata about ``domain`` and its ICU bucket.

        What the result already holds about a domain is kept.
        """
        if not isinstance(self._target, CatalogueMetadataAwareInterface):
            return
        for name in (domain, domain + INTL_DOMAIN_SUFFIX):
            for key, value in _entries(self._target.get_catalogue_metadata("", name)).items():
                if self._result.get_catalogue_metadata(key, name) is None:
                    self._result.set_catalogue_metadata(key, value, name)

    def _keep(
        self, catalogue: MessageCatalogueInterface, message_id: str, message: str, domain: str
    ) -> None:
        """Add a message of ``catalogue`` to the result, in its bucket, with its metadata."""
        intl_domain = domain + INTL_DOMAIN_SUFFIX
        bucket = intl_domain if catalogue.defines(message_id, intl_domain) else domain
        self._result.add({message_id: message}, bucket)
        if isinstance(catalogue, MetadataAwareInterface):
            metadata = catalogue.get_metadata(message_id, bucket)
            if metadata is not None:
                self._result.set_metadata(message_id, metadata, bucket)

    def _batch(self, domain: str, batch: Batch) -> dict[str, str]:
        if domain not in self.get_domains():
            msg = f'Invalid domain: "{domain}".'
            raise InvalidArgumentError(msg)
        if domain not in self._messages:
            self._process_domain(domain)
        return dict(self._messages[domain][batch])


def _entries(metadata: object) -> Mapping[str, object]:
    """Read the metadata of one domain, as a catalogue hands it out, ``None`` meaning none."""
    return cast("Mapping[str, object] | None", metadata) or {}

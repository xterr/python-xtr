"""Catalogues of several locales held together, and compared with another such bag."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .catalogue import AbstractOperation, TargetOperation
from .exception import InvalidArgumentError
from .message_catalogue import MessageCatalogue
from .translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslatorBag"]


@final
class TranslatorBag(TranslatorBagInterface):
    """One catalogue per locale, filled by hand rather than read by a translator.

    Pulling translations from a remote service and pushing them back are its use: the bag of
    what the service holds is compared with the bag of what the local files hold, and only the
    difference is sent.

    Example:
        >>> local = TranslatorBag()
        >>> local.add_catalogue(MessageCatalogue("en", {"messages": {"a": "A", "b": "B"}}))
        >>> remote = TranslatorBag()
        >>> remote.add_catalogue(MessageCatalogue("en", {"messages": {"a": "A"}}))
        >>> [catalogue.all() for catalogue in local.diff(remote).get_catalogues()]
        [{'messages': {'b': 'B'}}]
    """

    __slots__ = ("_catalogues",)

    def __init__(self) -> None:
        """Start empty."""
        self._catalogues: dict[str, MessageCatalogueInterface] = {}

    def add_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        """Hold ``catalogue`` as the one of its locale.

        When the bag already holds a catalogue of that locale, its messages are merged into
        ``catalogue`` and win over those ``catalogue`` brought.

        Args:
            catalogue: The catalogue to hold; changed in place by the merge.
        """
        locale = catalogue.get_locale()
        existing = self._catalogues.get(locale)
        if existing is not None:
            catalogue.add_catalogue(existing)
        self._catalogues[locale] = catalogue

    def add_bag(self, bag: TranslatorBagInterface) -> None:
        """Add every catalogue of ``bag``, as :meth:`add_catalogue` does."""
        for catalogue in bag.get_catalogues():
            self.add_catalogue(catalogue)

    @override
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        """Return the catalogue of ``locale``, holding a new empty one when there is none yet.

        Args:
            locale: The locale; a bag has no locale in use, so it must be given.

        Raises:
            InvalidArgumentError: If ``locale`` is ``None``.
        """
        if locale is None:
            msg = "A translator bag has no default locale: name the locale of the catalogue."
            raise InvalidArgumentError(msg)
        catalogue = self._catalogues.get(locale)
        if catalogue is None:
            catalogue = self._catalogues[locale] = MessageCatalogue(locale)
        return catalogue

    @override
    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return list(self._catalogues.values())

    def diff(self, diff_bag: TranslatorBagInterface) -> TranslatorBag:
        """Return the messages of this bag that ``diff_bag`` lacks.

        Each domain's messages are listed under its bare name, ICU ones included.

        Args:
            diff_bag: The bag to compare with; a locale it lacks gets an empty catalogue there.

        Returns:
            A new bag, with a catalogue for each locale this one holds.
        """
        diff = TranslatorBag()
        for locale, catalogue in list(self._catalogues.items()):
            operation = TargetOperation(diff_bag.get_catalogue(locale), catalogue)
            operation.move_messages_to_intl_domains_if_possible(AbstractOperation.NEW_BATCH)
            new_catalogue = MessageCatalogue(locale)
            for domain in catalogue.get_domains():
                new_catalogue.add(operation.get_new_messages(domain), domain)
            diff.add_catalogue(new_catalogue)
        return diff

    def intersect(self, intersect_bag: TranslatorBagInterface) -> TranslatorBag:
        """Return the messages this bag shares with ``intersect_bag``, with this bag's text.

        A message is left out when its text is also that of a message ``intersect_bag`` alone
        holds: what the two share is told apart from what is new by the texts, not the ids.

        Args:
            intersect_bag: The bag to compare with; a locale it lacks gets an empty catalogue
                there.

        Returns:
            A new bag, with a catalogue for each locale this one holds.
        """
        intersection = TranslatorBag()
        for locale, catalogue in list(self._catalogues.items()):
            operation = TargetOperation(catalogue, intersect_bag.get_catalogue(locale))
            operation.move_messages_to_intl_domains_if_possible(AbstractOperation.OBSOLETE_BATCH)
            shared_catalogue = MessageCatalogue(locale)
            for domain in operation.get_domains():
                new_texts = set(operation.get_new_messages(domain).values())
                shared_catalogue.add(
                    {
                        message_id: message
                        for message_id, message in operation.get_messages(domain).items()
                        if message not in new_texts
                    },
                    domain,
                )
            intersection.add_catalogue(shared_catalogue)
        return intersection

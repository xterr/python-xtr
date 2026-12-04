"""What a catalogue of one locale's messages answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Protocol, overload, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["INTL_DOMAIN_SUFFIX", "MessageCatalogueInterface"]

#: Appended to a domain's name for the bucket of its messages written in ICU MessageFormat. The
#: formatter reads those with an ICU formatter and every other message with plain parameter
#: replacement, so a domain keeps the two kinds apart while callers keep using its bare name.
INTL_DOMAIN_SUFFIX: Final = "+intl-icu"


@runtime_checkable
class MessageCatalogueInterface(Protocol):
    """The messages of one locale, grouped by domain, with the catalogue to fall back on.

    A domain is a named group of messages — ``messages``, ``security``, ``validators``. Each
    domain holds two buckets: its ICU messages under ``<domain>+intl-icu`` and its plain ones
    under ``<domain>``. An id lives in one of them at a time, and asking a domain by its bare
    name reads both, the ICU bucket first.
    """

    def get_locale(self) -> str:
        """Return the locale the messages are written in."""
        ...

    def get_domains(self) -> list[str]:
        """Return the domains holding messages, by their bare names, each once."""
        ...

    @overload
    def all(self, domain: None = None) -> dict[str, dict[str, str]]: ...

    @overload
    def all(self, domain: str) -> dict[str, str]: ...

    def all(self, domain: str | None = None) -> dict[str, dict[str, str]] | dict[str, str]:
        """Return the messages of ``domain``, or of every domain.

        Args:
            domain: A bare domain name for both its buckets merged, the ICU one winning; a name
                ending in :data:`INTL_DOMAIN_SUFFIX` for that bucket alone; ``None`` for every
                domain, keyed by bare name, each merged the same way.

        Returns:
            A copy: changing it leaves the catalogue as it was.
        """
        ...

    def set(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        translation: str,
        domain: str = "messages",
    ) -> None:
        """Translate one message.

        Args:
            id: The message id.
            translation: What the id reads as in this locale.
            domain: The domain the message belongs to.
        """
        ...

    def has(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        domain: str = "messages",
    ) -> bool:
        """Tell whether the message is translated here or in a catalogue this one falls back on.

        Args:
            id: The message id.
            domain: The domain the message belongs to.
        """
        ...

    def defines(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        domain: str = "messages",
    ) -> bool:
        """Tell whether this catalogue itself translates the message, ignoring its fallbacks.

        Args:
            id: The message id.
            domain: The domain the message belongs to.
        """
        ...

    def get(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        domain: str = "messages",
    ) -> str:
        """Return the message's translation, looking through the fallbacks when this lacks it.

        Args:
            id: The message id.
            domain: The domain the message belongs to.

        Returns:
            The translation, or ``id`` itself when no catalogue in the chain has one.
        """
        ...

    def replace(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        """Drop every message of ``domain``, from both its buckets, and add ``messages``.

        Args:
            messages: Translations keyed by message id.
            domain: The domain to replace.
        """
        ...

    def add(self, messages: Mapping[str, str], domain: str = "messages") -> None:
        """Add or overwrite translations of ``domain``.

        An id added to one bucket of a domain leaves the other, so a message stays either ICU
        or plain, as it was last written.

        Args:
            messages: Translations keyed by message id.
            domain: The bucket they go into: a bare name for the plain one, a name ending in
                :data:`INTL_DOMAIN_SUFFIX` for the ICU one.
        """
        ...

    def add_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        """Merge ``catalogue`` into this one, its messages winning, with its resources.

        Args:
            catalogue: A catalogue of the same locale.

        Raises:
            LogicError: If ``catalogue`` is of another locale.
        """
        ...

    def add_fallback_catalogue(self, catalogue: MessageCatalogueInterface) -> None:
        """Answer from ``catalogue`` whatever this one does not translate.

        Its resources join this catalogue's and those of every catalogue already falling back
        on this one, since a change to them changes what those answer too.

        Args:
            catalogue: The catalogue of the locale to fall back on.

        Raises:
            LogicError: If the chain would come back to a locale it already passed through.
        """
        ...

    def get_fallback_catalogue(self) -> MessageCatalogueInterface | None:
        """Return the catalogue this one falls back on, if any."""
        ...

    def get_resources(self) -> list[Path]:
        """Return the files the messages were read from, each once, in the order added."""
        ...

    def add_resource(self, resource: Path | None) -> None:
        """Record where messages were read from.

        Args:
            resource: The file they were read from, or ``None`` when they came from no file — a
                mapping in memory, a document held in a string. Nothing then tells when such
                messages change, so the catalogue stops being cacheable.
        """
        ...

    def is_cacheable(self) -> bool:
        """Tell whether every message came from a file, so a cache of them can be checked."""
        ...

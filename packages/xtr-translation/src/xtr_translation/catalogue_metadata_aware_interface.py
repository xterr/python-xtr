"""What a catalogue keeping notes about itself answers to."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["CatalogueMetadataAwareInterface"]


@runtime_checkable
class CatalogueMetadataAwareInterface(Protocol):
    """Gets, sets and deletes metadata about a catalogue's domains, per domain and key.

    Unlike message metadata, these notes describe a domain as a whole — what a file format
    carries in its header, such as the source language of an exchange file.
    """

    def get_catalogue_metadata(self, key: str = "", domain: str = "messages") -> object:
        """Return the catalogue metadata stored under ``key`` in ``domain``.

        Args:
            key: The key to read; ``""`` for every key of the domain, as a mapping.
            domain: The domain to read; ``""`` for every domain, as a mapping of mappings.

        Returns:
            The stored value, the mapping asked for, or ``None`` when nothing is stored there.
        """
        ...

    def set_catalogue_metadata(self, key: str, value: object, domain: str = "messages") -> None:
        """Store ``value`` under ``key`` in ``domain``, replacing what was there.

        Args:
            key: The key to write.
            value: What to store.
            domain: The domain to write in.
        """
        ...

    def delete_catalogue_metadata(self, key: str = "", domain: str = "messages") -> None:
        """Forget the catalogue metadata stored under ``key`` in ``domain``.

        Args:
            key: The key to forget; ``""`` for every key of the domain.
            domain: The domain to forget in; ``""`` for every domain.
        """
        ...

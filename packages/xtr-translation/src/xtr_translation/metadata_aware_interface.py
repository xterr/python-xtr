"""What a catalogue keeping notes about its messages answers to."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["MetadataAwareInterface"]


@runtime_checkable
class MetadataAwareInterface(Protocol):
    """Gets, sets and deletes metadata about messages, per domain and key.

    The keys are usually message ids and the values what a file format carries beside a
    message — notes for translators, the source text, the place in the code it is used.
    """

    def get_metadata(self, key: str = "", domain: str = "messages") -> object:
        """Return the metadata stored under ``key`` in ``domain``.

        Args:
            key: The key to read; ``""`` for every key of the domain, as a mapping.
            domain: The domain to read; ``""`` for every domain, as a mapping of mappings.

        Returns:
            The stored value, the mapping asked for, or ``None`` when nothing is stored there.
        """
        ...

    def set_metadata(self, key: str, value: object, domain: str = "messages") -> None:
        """Store ``value`` under ``key`` in ``domain``, replacing what was there.

        Args:
            key: The key to write.
            value: What to store.
            domain: The domain to write in.
        """
        ...

    def delete_metadata(self, key: str = "", domain: str = "messages") -> None:
        """Forget the metadata stored under ``key`` in ``domain``.

        Args:
            key: The key to forget; ``""`` for every key of the domain.
            domain: The domain to forget in; ``""`` for every domain.
        """
        ...

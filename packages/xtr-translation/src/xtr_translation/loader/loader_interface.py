"""What reads translations into a catalogue answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_translation.message_catalogue import MessageCatalogue

__all__ = ["LoaderInterface"]


@runtime_checkable
class LoaderInterface(Protocol):
    """Reads the messages of one locale and one domain from a resource.

    The translator keeps one loader per format and hands it each resource registered in that
    format: a file path for a file format, the messages themselves for an in-memory one.
    """

    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        """Read ``resource`` into a new catalogue for ``locale``, its messages in ``domain``.

        Raises:
            NotFoundResourceError: If the resource cannot be found.
            InvalidResourceError: If the resource holds nothing this loader can read.
        """
        ...

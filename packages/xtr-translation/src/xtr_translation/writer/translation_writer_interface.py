"""What writes a catalogue out in a format picked by name answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslationWriterInterface"]


@runtime_checkable
class TranslationWriterInterface(Protocol):
    """Writes a catalogue out in the format it is asked for by name.

    The commands that gather an application's messages write their catalogues through one.
    """

    def write(
        self,
        catalogue: MessageCatalogueInterface,
        format: str,  # noqa: A002 — the name every writer call uses.
        options: Mapping[str, object] | None = None,
    ) -> None:
        """Write every domain of ``catalogue`` out in ``format``.

        Args:
            catalogue: The messages to write.
            format: The name of the format to write them in.
            options: What the format's writing reads, as each format documents it.

        Raises:
            InvalidArgumentError: If nothing writes ``format``, or an option is not what the
                format needs.
        """
        ...

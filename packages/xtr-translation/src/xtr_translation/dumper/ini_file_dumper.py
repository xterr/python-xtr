"""Translations written as INI keys."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["IniFileDumper"]


@final
class IniFileDumper(FileDumper):
    r"""Writes a domain as ``id="text"`` lines, a quote inside the text escaped as ``\"``.

    A text spanning several lines does not read back: an INI value ends with its line.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        return "".join(
            f'{message_id}="{text.replace('"', '\\"')}"\n'
            for message_id, text in messages.all(domain).items()
        )

    @override
    def _get_extension(self) -> str:
        return "ini"

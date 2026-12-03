"""Translations written as a compiled gettext MO file."""

from __future__ import annotations

import struct
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.loader.mo_file_loader import MoFileLoader
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["MoFileDumper"]


@final
class MoFileDumper(FileDumper):
    """Writes a domain as a little-endian compiled gettext MO file, its texts in UTF-8.

    Messages are written in the catalogue's order, each id and text as it is: a message with
    plural forms keeps its ``|``-joined id and text. The file carries no hash table.

    An MO file is binary: :meth:`format_catalogue` returns its bytes as text, one character per
    byte (``content.encode("latin-1")`` gives the bytes back), and :meth:`dump` writes them so.

    Options:
        path: The directory the files are written under (required).
    """

    __slots__: tuple[str, ...] = ()

    @override
    def dump(
        self, messages: MessageCatalogueInterface, options: Mapping[str, object] | None = None
    ) -> None:
        directory = (options or {}).get("path")
        if not isinstance(directory, str | PathLike):
            msg = "The file dumper needs a path option."
            raise InvalidArgumentError(msg)
        base = Path(cast("str | PathLike[str]", directory))

        def write(domain: str) -> None:
            file = base / self._relative_path(domain, messages.get_locale())
            file.parent.mkdir(parents=True, exist_ok=True)
            _ = file.write_bytes(self.format_catalogue(messages, domain, options).encode("latin-1"))

        for domain in messages.get_domains():
            intl_domain = domain + INTL_DOMAIN_SUFFIX
            intl_messages = messages.all(intl_domain)
            if not intl_messages:
                write(domain)
                continue
            write(intl_domain)
            # Set the ICU messages aside so the plain file holds only the plain ones.
            messages.replace({}, intl_domain)
            try:
                if messages.all(domain):
                    write(domain)
            finally:
                messages.replace(intl_messages, intl_domain)

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        sources = bytearray()
        targets = bytearray()
        offsets: list[tuple[int, int, int, int]] = []
        for source, target in messages.all(domain).items():
            source_bytes = source.encode()
            target_bytes = target.encode()
            offsets.append((len(sources), len(source_bytes), len(targets), len(target_bytes)))
            # Each string is led by a NUL, which also ends the one before it.
            sources += b"\0" + source_bytes
            targets += b"\0" + target_bytes
        count = len(offsets)
        header_size = MoFileLoader.MO_HEADER_SIZE
        hashes_offset = header_size + 16 * count
        header = struct.pack(
            "<7I",
            MoFileLoader.MO_LITTLE_ENDIAN_MAGIC,
            0,
            count,
            header_size,
            header_size + 8 * count,
            0,
            hashes_offset,
        )
        sources_start = hashes_offset + 1
        targets_start = sources_start + len(sources)
        id_table = b"".join(
            struct.pack("<2I", length, offset + sources_start) for offset, length, _, _ in offsets
        )
        text_table = b"".join(
            struct.pack("<2I", length, offset + targets_start) for _, _, offset, length in offsets
        )
        return (header + id_table + text_table + sources + targets).decode("latin-1")

    @override
    def _get_extension(self) -> str:
        return "mo"

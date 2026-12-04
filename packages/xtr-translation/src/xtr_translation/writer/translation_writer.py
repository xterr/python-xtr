"""Catalogues written out by the dumper added for a format."""

from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.exception import InvalidArgumentError

from .translation_writer_interface import TranslationWriterInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.dumper import DumperInterface
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslationWriter"]


@final
class TranslationWriter(TranslationWriterInterface):
    """Hands a catalogue to the dumper added for the format it is to be written in.

    Options:
        path: The directory the dumper writes under. When given, it is created first, with every
            missing directory above it, so a dumper finds it in place. It is passed on to the
            dumper like every other option.
    """

    __slots__ = ("_dumpers",)

    def __init__(self) -> None:
        """Start with no dumper: a format is written once one is added for it."""
        self._dumpers: dict[str, DumperInterface] = {}

    def add_dumper(
        self,
        format: str,  # noqa: A002 — the name every writer call uses.
        dumper: DumperInterface,
    ) -> None:
        """Write the catalogues asked for in ``format`` with ``dumper``.

        Args:
            format: The name the format is asked for by. A dumper added again for a format
                replaces the one it had.
            dumper: The dumper writing them.
        """
        self._dumpers[format] = dumper

    def get_formats(self) -> list[str]:
        """Return the formats a dumper was added for, in the order they were first added."""
        return list(self._dumpers)

    @override
    def write(
        self,
        catalogue: MessageCatalogueInterface,
        format: str,
        options: Mapping[str, object] | None = None,
    ) -> None:
        """Write every domain of ``catalogue`` out in ``format``.

        Raises:
            InvalidArgumentError: If no dumper was added for ``format``, if the ``path`` option
                is neither text nor a path, or if the dumper refuses an option.
            OSError: If the ``path`` directory cannot be created — something other than a
                directory is in its place, for one.
        """
        dumper = self._dumpers.get(format)
        if dumper is None:
            msg = f'There is no dumper associated with format "{format}".'
            raise InvalidArgumentError(msg)
        directory = (options or {}).get("path")
        if directory is not None:
            if not isinstance(directory, str | PathLike):
                msg = f"The path option must name a directory, got {directory!r}."
                raise InvalidArgumentError(msg)
            Path(cast("str | PathLike[str]", directory)).mkdir(parents=True, exist_ok=True)
        dumper.dump(catalogue, options)

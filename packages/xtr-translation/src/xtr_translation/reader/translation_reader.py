"""Translation files found under a directory, read into a catalogue."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, NoReturn, final, override

from .translation_reader_interface import TranslationReaderInterface

if TYPE_CHECKING:
    from collections.abc import Iterator
    from os import PathLike

    from xtr_translation.loader import LoaderInterface
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["TranslationReader"]


@final
class TranslationReader(TranslationReaderInterface):
    """Reads every file named ``<domain>.<locale>.<format>`` under a directory.

    A file is read by the loader added for its format, into the domain its name starts with:
    everything before the locale, dots included, so ``admin.users.fr.json`` holds the
    ``admin.users`` domain. The search goes through every subdirectory but leaves hidden files
    and directories alone — those whose name starts with a dot — and never walks into a symbolic
    link, so a link pointing back up the tree cannot make it loop; a link to a file is read as
    the file.

    Where two files translate the same message, the one read last wins. Formats are read in the
    order their loaders were added; within a format, a directory's own files come before those
    of its subdirectories, each level in name order.
    """

    __slots__ = ("_loaders",)

    def __init__(self) -> None:
        """Start with no loader: a format is read once one is added for it."""
        self._loaders: dict[str, LoaderInterface] = {}

    def add_loader(
        self,
        format: str,  # noqa: A002 — the name every reader call uses.
        loader: LoaderInterface,
    ) -> None:
        """Read the files whose name ends in ``.<locale>.<format>`` with ``loader``.

        Args:
            format: The extension the files of the format end in, without its dot. A loader
                added again for a format replaces the one it had.
            loader: The loader reading them.
        """
        self._loaders[format] = loader

    @override
    def read(self, directory: str | PathLike[str], catalogue: MessageCatalogueInterface) -> None:
        """Add to ``catalogue`` the messages of the files under ``directory`` in its locale.

        Raises:
            NotFoundResourceError: If a file found cannot be opened — a link leading nowhere,
                for one.
            InvalidResourceError: If a file found holds nothing its format can read.
            OSError: If a directory under ``directory`` cannot be listed.
        """
        root = Path(directory)
        if not self._loaders or not root.is_dir():
            return
        locale = catalogue.get_locale()
        files = list(_files_under(root))
        for extension, loader in self._loaders.items():
            suffix = f".{locale}.{extension}"
            for file in files:
                if file.name.endswith(suffix) and not file.is_dir():
                    domain = file.name.removesuffix(suffix)
                    catalogue.add_catalogue(loader.load(file, locale, domain))


def _files_under(root: Path) -> Iterator[Path]:
    """Yield every entry under ``root`` but the directories walked into and the hidden ones.

    Only real directories are walked into: a symbolic link is yielded, whatever it leads to.
    Each directory's entries come in name order, before those of its subdirectories.
    """
    for directory, subdirectories, names in root.walk(on_error=_raise):
        subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
        yield from (directory / name for name in sorted(names) if not name.startswith("."))


def _raise(error: OSError) -> NoReturn:
    """Stop at a directory that cannot be listed, rather than read on as if it held nothing."""
    raise error

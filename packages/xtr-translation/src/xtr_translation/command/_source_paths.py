"""Where the commands comparing code with catalogues look: translation files and source code."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, final

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from collections.abc import Iterable

    from xtr_translation.extractor.extractor_interface import ExtractorInterface
    from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface

__all__ = ["SourcePaths", "extract_messages", "load_messages"]


@final
@dataclass(frozen=True, slots=True)
class SourcePaths:
    """The directories configured for an application, and those of its bundles.

    A bundle's directory is where its package lives: its messages are read from the
    ``translations`` folder inside, and its code is searched for the messages it uses.
    """

    default_translations_path: str | None = None
    translations_paths: tuple[str, ...] = ()
    code_paths: tuple[str, ...] = ()
    bundle_directories: Mapping[str, str] = field(default_factory=dict[str, str])

    def resolve(
        self, bundle: str | None, *, all_bundles: bool = False
    ) -> tuple[list[str], list[str], str | None]:
        """Return the translation paths, the code paths and the bundle name to work on.

        Args:
            bundle: A bundle name or a directory narrowing the work to it, or ``None`` for the
                application's own paths.
            all_bundles: Whether every bundle's paths are added to the application's.

        Raises:
            InvalidArgumentError: If ``bundle`` is neither a bundle nor a directory holding a
                ``translations`` folder, or there is no code to search at all.
        """
        translations = [*self.translations_paths]
        if self.default_translations_path:
            translations.append(self.default_translations_path)
        code = [*self.code_paths]
        name: str | None = None
        if bundle is not None:
            directory = self.bundle_directories.get(bundle)
            if directory is None:
                translations = [_translations_of(bundle)]
                if not Path(translations[0]).is_dir():
                    raise InvalidArgumentError(
                        f'"{translations[0]}" is neither an enabled bundle nor a directory.'
                    )
                code = [bundle]
            else:
                translations = [_translations_of(directory)]
                if self.default_translations_path:
                    translations.append(self.default_translations_path)
                code = [directory]
                name = bundle
        elif all_bundles:
            for directory in self.bundle_directories.values():
                translations.append(_translations_of(directory))
                code.append(directory)
        if not code:
            raise InvalidArgumentError(
                'There is no code to look for messages in: set "translation.code_paths", or '
                "name a bundle or a directory."
            )
        return translations, code, name


def extract_messages(
    extractor: ExtractorInterface, locale: str, paths: Iterable[str]
) -> MessageCatalogue:
    """Return the messages ``extractor`` finds under ``paths``, each searched once.

    A path that does not exist is skipped, and so is one inside another path searched.
    """
    catalogue = MessageCatalogue(locale)
    for path in _outermost(paths):
        extractor.extract(path, catalogue)
    return catalogue


def load_messages(
    reader: TranslationReaderInterface, locale: str, paths: Iterable[str]
) -> MessageCatalogue:
    """Return the messages of ``locale`` read from the directories of ``paths`` that exist."""
    catalogue = MessageCatalogue(locale)
    for path in paths:
        if Path(path).is_dir():
            reader.read(path, catalogue)
    return catalogue


def _outermost(paths: Iterable[str]) -> list[str]:
    """Return the existing ``paths``, resolved and sorted, without those inside another."""
    kept: list[str] = []
    for path in sorted({os.path.realpath(path) for path in paths if Path(path).exists()}):
        if not any(path.startswith(parent + os.sep) for parent in kept):
            kept.append(path)
    return kept


def _translations_of(directory: str) -> str:
    return str(Path(directory) / "translations")

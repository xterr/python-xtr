"""Several extractors run as one."""

from __future__ import annotations

from os import PathLike
from typing import TYPE_CHECKING, final, override

from .extractor_interface import ExtractorInterface

if TYPE_CHECKING:
    from collections.abc import Iterable

    from xtr_translation.message_catalogue import MessageCatalogue

__all__ = ["ChainExtractor"]


@final
class ChainExtractor(ExtractorInterface):
    """Runs every extractor added, in the order they were added, over the same files.

    Each extractor reads the kinds of files it knows, so one run finds the messages of every
    kind of source an application has.
    """

    __slots__: tuple[str, ...] = ("_extractors",)

    def __init__(self) -> None:
        """Start with no extractor: nothing is found until one is added."""
        self._extractors: dict[str, ExtractorInterface] = {}

    def add_extractor(
        self,
        format: str,  # noqa: A002 — the name every extractor call uses.
        extractor: ExtractorInterface,
    ) -> None:
        """Run ``extractor`` too.

        Args:
            format: The name the extractor is known by. An extractor added again under a name
                replaces the one it had.
            extractor: The extractor to run.
        """
        self._extractors[format] = extractor

    @override
    def set_prefix(self, prefix: str) -> None:
        """Set ``prefix`` on every extractor added so far."""
        for extractor in self._extractors.values():
            extractor.set_prefix(prefix)

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        # Several files are read once, so a generator reaches every extractor whole.
        files = resource if isinstance(resource, str | PathLike) else list(resource)
        for extractor in self._extractors.values():
            extractor.extract(files, catalogue)

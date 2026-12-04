from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, final, override

from xtr_translation.extractor import ChainExtractor, ExtractorInterface
from xtr_translation.message_catalogue import MessageCatalogue

if TYPE_CHECKING:
    from collections.abc import Iterable


@final
class _RecordingExtractor(ExtractorInterface):
    """Adds, for each file it is given, a message naming itself and the file."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.prefix = ""

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        files = [resource] if isinstance(resource, str | PathLike) else list(resource)
        for file in files:
            catalogue.set(f"{self.name}:{file}", self.prefix)

    @override
    def set_prefix(self, prefix: str) -> None:
        self.prefix = prefix


def test_it_is_an_extractor() -> None:
    assert isinstance(ChainExtractor(), ExtractorInterface)


def test_every_extractor_added_extracts_in_the_order_added() -> None:
    chain = ChainExtractor()
    chain.add_extractor("first", _RecordingExtractor("first"))
    chain.add_extractor("second", _RecordingExtractor("second"))
    catalogue = MessageCatalogue("en")

    chain.extract("src", catalogue)

    assert list(catalogue.all("messages")) == ["first:src", "second:src"]


def test_files_given_by_a_generator_reach_every_extractor() -> None:
    chain = ChainExtractor()
    chain.add_extractor("first", _RecordingExtractor("first"))
    chain.add_extractor("second", _RecordingExtractor("second"))
    catalogue = MessageCatalogue("en")

    chain.extract((file for file in ("a.py", "b.py")), catalogue)

    assert list(catalogue.all("messages")) == [
        "first:a.py",
        "first:b.py",
        "second:a.py",
        "second:b.py",
    ]


def test_a_path_is_handed_on_as_it_is() -> None:
    chain = ChainExtractor()
    chain.add_extractor("first", _RecordingExtractor("first"))
    catalogue = MessageCatalogue("en")

    chain.extract(Path("src"), catalogue)

    assert list(catalogue.all("messages")) == ["first:src"]


def test_an_extractor_added_again_under_a_name_replaces_the_first() -> None:
    chain = ChainExtractor()
    chain.add_extractor("python", _RecordingExtractor("old"))
    chain.add_extractor("python", _RecordingExtractor("new"))
    catalogue = MessageCatalogue("en")

    chain.extract("src", catalogue)

    assert list(catalogue.all("messages")) == ["new:src"]


def test_the_prefix_is_set_on_every_extractor_added_so_far() -> None:
    first = _RecordingExtractor("first")
    later = _RecordingExtractor("later")
    chain = ChainExtractor()
    chain.add_extractor("first", first)

    chain.set_prefix("__")
    chain.add_extractor("later", later)

    assert (first.prefix, later.prefix) == ("__", "")


def test_without_extractors_nothing_is_found() -> None:
    catalogue = MessageCatalogue("en")

    ChainExtractor().extract("src", catalogue)

    assert catalogue.all() == {}

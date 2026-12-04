"""``translation:extract``: the messages code uses, listed or merged into the translation files.

The upstream cases come first, a bundle standing for a directory holding a ``translations``
folder and its code; completion is not ported, the console completing nothing. The rest pin
the refusals, ``--no-fill``, ``--as-tree`` and a run against the real extractor and writer.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from xtr_translation import (
    MessageCatalogue,
    TranslationReader,
    TranslationWriter,
    XliffFileDumper,
    XliffFileLoader,
    YamlFileDumper,
)
from xtr_translation.command import TranslationExtractCommand
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.extractor import ChainExtractor, PythonAstExtractor
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.extractor.visitor import TranslatableMessageVisitor, TransMethodVisitor
from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface
from xtr_translation.writer.translation_writer_interface import TranslationWriterInterface

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping
    from os import PathLike
    from pathlib import Path

    from xtr_console import CommandTester

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

pytestmark = pytest.mark.anyio


@final
class _FixedExtractor(ExtractorInterface):
    """Finds the same messages, by domain, wherever it looks, behind the prefix set."""

    def __init__(self, messages: Mapping[str, Mapping[str, str]]) -> None:
        self._messages = messages
        self._prefix = ""

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        for domain, messages in self._messages.items():
            catalogue.add({key: self._prefix + value for key, value in messages.items()}, domain)

    @override
    def set_prefix(self, prefix: str) -> None:
        self._prefix = prefix


@final
class _FixedReader(TranslationReaderInterface):
    """Reads the same messages, for every locale, out of any directory."""

    def __init__(self, messages: Mapping[str, str]) -> None:
        self._messages = messages

    @override
    def read(self, directory: str | PathLike[str], catalogue: MessageCatalogueInterface) -> None:
        catalogue.add(self._messages)


@final
class _RecordingWriter(TranslationWriterInterface):
    """Writes nothing; keeps each catalogue and options it was handed."""

    def __init__(self) -> None:
        self.written: list[tuple[MessageCatalogueInterface, str, Mapping[str, object]]] = []

    def get_formats(self) -> list[str]:
        return ["xlf", "yml", "yaml"]

    @override
    def write(
        self,
        catalogue: MessageCatalogueInterface,
        format: str,
        options: Mapping[str, object] | None = None,
    ) -> None:
        self.written.append((catalogue, format, dict(options or {})))


@final
class _WriterWithoutFormats(TranslationWriterInterface):
    @override
    def write(
        self,
        catalogue: MessageCatalogueInterface,
        format: str,
        options: Mapping[str, object] | None = None,
    ) -> None:
        del catalogue, format, options


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "translations").mkdir()
    (tmp_path / "src").mkdir()
    return tmp_path


def _tester(
    project: Path,
    extracted: Mapping[str, Mapping[str, str]],
    loaded: Mapping[str, str] | None = None,
    writer: _RecordingWriter | None = None,
) -> CommandTester:
    command = TranslationExtractCommand(
        writer or _RecordingWriter(),
        _FixedReader(loaded or {}),
        _FixedExtractor(extracted),
        "en",
        default_translations_path=str(project / "translations"),
        code_paths=(str(project / "src"),),
        bundle_directories={"foo": str(project)},
    )
    return command_tester(command, "translation:extract")


def _flat(display: str) -> str:
    return re.sub(r"\s+", "", display)


async def test_dump_messages_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean"])

    assert "foo" in tester.display
    assert "1 message was successfully extracted" in tester.display


async def test_dump_messages_as_tree_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean", "--as-tree", "1"])

    assert "foo" in tester.display
    assert "1 message was successfully extracted" in tester.display


async def test_dump_sorted_messages_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo", "test": "test", "bar": "bar"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean", "--sort", "asc"])

    assert "*bar*foo*test" in _flat(tester.display)
    assert "3 messages were successfully extracted" in tester.display


async def test_dump_reverse_sorted_messages_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo", "test": "test", "bar": "bar"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean", "--sort", "desc"])

    assert "*test*foo*bar" in _flat(tester.display)
    assert "3 messages were successfully extracted" in tester.display


async def test_dump_wrong_sort_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo", "test": "test", "bar": "bar"}})

    code = await tester.execute(["en", "foo", "--dump-messages", "--clean", "--sort", "test"])

    assert code == ExitCode.FAILURE
    assert "[ERROR] Wrong sort order" in tester.display


async def test_dump_messages_and_clean_in_root_directory(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}})

    _ = await tester.execute(["en", "--dump-messages", "--clean"])

    assert "foo" in tester.display
    assert "1 message was successfully extracted" in tester.display


async def test_dump_two_messages_and_clean(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo", "bar": "bar"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean"])

    assert "foo" in tester.display
    assert "bar" in tester.display
    assert "2 messages were successfully extracted" in tester.display


async def test_dump_messages_for_specific_domain(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}, "mydomain": {"bar": "bar"}})

    _ = await tester.execute(["en", "foo", "--dump-messages", "--clean", "--domain", "mydomain"])

    assert "bar" in tester.display
    assert "1 message was successfully extracted" in tester.display


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        ((), ["foo", "test", "bar"]),
        (("--sort", "asc"), ["bar", "foo", "test"]),
        (("--sort", "desc"), ["test", "foo", "bar"]),
    ],
)
async def test_write_messages(project: Path, sort: tuple[str, ...], expected: list[str]) -> None:
    writer = _RecordingWriter()
    tester = _tester(
        project, {"messages": {"foo": "foo", "test": "test", "bar": "bar"}}, writer=writer
    )

    _ = await tester.execute(["en", "foo", "--force", *sort])

    assert "Translation files were successfully updated." in tester.display
    assert list(writer.written[0][0].all("messages")) == expected


async def test_write_messages_in_root_directory(project: Path) -> None:
    writer = _RecordingWriter()
    tester = _tester(project, {"messages": {"foo": "foo"}}, writer=writer)

    _ = await tester.execute(["en", "--force"])

    assert "Translation files were successfully updated." in tester.display
    catalogue, written_format, options = writer.written[0]
    assert written_format == "xlf"
    assert options == {
        "path": str(project / "translations"),
        "default_locale": "en",
        "xliff_version": "1.2",
    }
    assert catalogue.all("messages") == {"foo": "__foo"}


async def test_write_messages_for_specific_domain(project: Path) -> None:
    writer = _RecordingWriter()
    tester = _tester(
        project, {"messages": {"foo": "foo"}, "mydomain": {"bar": "bar"}}, writer=writer
    )

    _ = await tester.execute(["en", "foo", "--force", "--domain", "mydomain"])

    assert "Translation files were successfully updated." in tester.display
    assert writer.written[0][0].get_domains() == ["mydomain"]


async def test_no_fill_leaves_the_new_messages_empty(project: Path) -> None:
    writer = _RecordingWriter()
    tester = _tester(
        project, {"messages": {"greeting": "greeting"}}, {"kept": "Kept"}, writer=writer
    )

    _ = await tester.execute(["en", "--force", "--no-fill", "--prefix", "new_"])

    assert writer.written[0][0].all("messages") == {"kept": "Kept", "greeting": ""}


async def test_as_tree_asks_the_writer_for_a_tree(project: Path) -> None:
    writer = _RecordingWriter()
    tester = _tester(project, {"messages": {"a.b": "a.b"}}, writer=writer)

    _ = await tester.execute(["en", "--force", "--format", "yaml", "--as-tree", "3"])

    _, written_format, options = writer.written[0]
    assert written_format == "yaml"
    assert options["as_tree"] is True
    assert options["inline"] == 3


async def test_xlf20_writes_xliff_version_2(project: Path) -> None:
    writer = _RecordingWriter()
    tester = _tester(project, {"messages": {"foo": "foo"}}, writer=writer)

    _ = await tester.execute(["en", "--force", "--dump-messages", "--format", "xlf20"])

    assert writer.written[0][1:] == (
        "xlf",
        {"path": str(project / "translations"), "default_locale": "en", "xliff_version": "2.0"},
    )
    assert "Xliff output version is 2.0" in tester.display
    assert "and translation files were updated" in tester.display


async def test_neither_force_nor_dump_messages_is_refused(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}})

    code = await tester.execute(["en"])

    assert code == ExitCode.FAILURE
    assert "You must choose one of --force or --dump-messages" in tester.display


async def test_a_format_nothing_writes_is_refused(project: Path) -> None:
    tester = _tester(project, {"messages": {"foo": "foo"}})

    code = await tester.execute(["en", "--force", "--format", "csv"])

    assert code == ExitCode.FAILURE
    assert "Supported formats are: xlf, yml, yaml, xlf12 and xlf20." in tester.display


async def test_without_any_message_it_warns_and_succeeds(project: Path) -> None:
    tester = _tester(project, {})

    code = await tester.execute(["en", "--force"])

    assert code == ExitCode.SUCCESS
    assert "No translation messages were found." in tester.display


async def test_without_code_to_search_it_names_the_setting() -> None:
    command = TranslationExtractCommand(
        _RecordingWriter(), _FixedReader({}), _FixedExtractor({}), "en"
    )

    with pytest.raises(InvalidArgumentError) as raised:
        _ = await command_tester(command, "translation:extract").execute(["en", "--force"])

    assert '"translation.code_paths"' in str(raised.value)


def test_a_writer_not_listing_its_formats_is_refused() -> None:
    with pytest.raises(InvalidArgumentError) as raised:
        _ = TranslationExtractCommand(
            _WriterWithoutFormats(), _FixedReader({}), _FixedExtractor({}), "en"
        )

    assert str(raised.value) == (
        'The writer "_WriterWithoutFormats" does not list the formats it writes: it must '
        "define get_formats()."
    )


async def test_without_a_translations_directory_writing_names_the_setting(project: Path) -> None:
    command = TranslationExtractCommand(
        _RecordingWriter(),
        _FixedReader({}),
        _FixedExtractor({"messages": {"foo": "foo"}}),
        "en",
        code_paths=(str(project / "src"),),
    )

    with pytest.raises(InvalidArgumentError) as raised:
        _ = await command_tester(command, "translation:extract").execute(["en", "--force"])

    assert '"translation.default_path"' in str(raised.value)


async def test_code_is_extracted_into_xliff_files(project: Path) -> None:
    _ = (project / "src" / "page.py").write_text(
        'translator.trans("welcome")\nt("goodbye", domain="admin")\n'
    )
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    writer = TranslationWriter()
    writer.add_dumper("xlf", XliffFileDumper())
    writer.add_dumper("yaml", YamlFileDumper())
    extractor = ChainExtractor()
    extractor.add_extractor(
        "python", PythonAstExtractor([TransMethodVisitor(), TranslatableMessageVisitor()])
    )
    command = TranslationExtractCommand(
        writer,
        reader,
        extractor,
        "en",
        default_translations_path=str(project / "translations"),
        code_paths=(str(project / "src"),),
    )
    tester = command_tester(command, "translation:extract")

    code = await tester.execute(["fr", "--force", "--dump-messages"])

    assert code == ExitCode.SUCCESS
    # A domain no file wrote yet starts in ICU messages.
    assert sorted(path.name for path in (project / "translations").iterdir()) == [
        "admin+intl-icu.fr.xlf",
        "messages+intl-icu.fr.xlf",
    ]
    catalogue = MessageCatalogue("fr")
    reader.read(project / "translations", catalogue)
    assert catalogue.all() == {
        "messages": {"welcome": "__welcome"},
        "admin": {"goodbye": "__goodbye"},
    }

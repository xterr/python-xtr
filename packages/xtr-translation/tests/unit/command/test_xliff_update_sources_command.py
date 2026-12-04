"""``translation:update-xliff-sources``: each XLIFF source set to the default locale's text.

The upstream cases come first; completion is not ported, the console completing nothing.
Those reading the source back from the file written wait on the XLIFF dumper writing a
message's ``source`` metadata as its source; until it does they are expected to fail, and
what the command hands the writer is pinned through a recording writer instead.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from xtr_translation.command.xliff_update_sources_command import XliffUpdateSourcesCommand
from xtr_translation.dumper import XliffFileDumper
from xtr_translation.loader import XliffFileLoader, YamlFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.reader import TranslationReader
from xtr_translation.writer import TranslationWriter, TranslationWriterInterface

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from xtr_console import CommandTester

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

pytestmark = pytest.mark.anyio

_NAME = "translation:update-xliff-sources"


@pytest.fixture
def app_dir(tmp_path: Path) -> Path:
    (tmp_path / "translations").mkdir()
    return tmp_path


def _tester(
    app_dir: Path, more_paths: Sequence[Path] = (), enabled_locales: Sequence[str] = ()
) -> CommandTester:
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    writer = TranslationWriter()
    writer.add_dumper("xlf", XliffFileDumper())
    paths = [*(str(path) for path in more_paths), str(app_dir / "translations")]
    return command_tester(
        XliffUpdateSourcesCommand(writer, reader, "en", paths, enabled_locales), _NAME
    )


def _xliff1(locale: str, resname: str, source: str, target: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">
  <file source-language="en" target-language="{locale}" datatype="plaintext" original="file.ext">
    <header>
      <tool tool-id="xtr" tool-name="xtr"/>
    </header>
    <body>
      <trans-unit id="some-id" resname="{resname}">
        <source>{source}</source>
        <target>{target}</target>
      </trans-unit>
    </body>
  </file>
</xliff>
"""


def _xliff2(locale: str, name: str, source: str, target: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<xliff xmlns="urn:oasis:names:tc:xliff:document:2.0" version="2.0" srcLang="en" trgLang="{locale}">
  <file id="messages.{locale}">
    <unit id="some-id" name="{name}">
      <segment>
        <source>{source}</source>
        <target>{target}</target>
      </segment>
    </unit>
  </file>
</xliff>
"""


def _file(app_dir: Path, content: str, name: str, directory: str = "translations") -> Path:
    path = app_dir / directory / name
    _ = path.write_text(content, encoding="utf-8")
    return path


def _has_source(source: str, path: Path) -> bool:
    return f"<source>{source}</source>" in path.read_text(encoding="utf-8")


def _source_metadata(catalogue: MessageCatalogueInterface, domain: str) -> dict[str, object]:
    """Return the ``source`` metadata of each message of ``domain`` — that domain alone."""
    assert isinstance(catalogue, MessageCatalogue)
    everything = catalogue.get_metadata("", "")
    assert isinstance(everything, dict)
    return {
        key: metadata["source"]
        for key, metadata in cast("dict[str, dict[str, dict[str, object]]]", everything)
        .get(domain, {})
        .items()
    }


@final
class _RecordingWriter(TranslationWriterInterface):
    """Keeps what it is asked to write: the catalogue, its format and the options."""

    def __init__(self) -> None:
        self.written: list[tuple[MessageCatalogueInterface, str, Mapping[str, object]]] = []

    @override
    def write(
        self,
        catalogue: MessageCatalogueInterface,
        format: str,
        options: Mapping[str, object] | None = None,
    ) -> None:
        self.written.append((catalogue, format, options or {}))


async def test_the_default_locale_text_is_handed_to_the_writer_as_the_source(
    app_dir: Path,
) -> None:
    _ = _file(app_dir, _xliff1("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    _ = _file(app_dir, _xliff1("fr", "hello", "hello", "Bonjour !"), "messages.fr.xlf")
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    writer = _RecordingWriter()
    translations = str(app_dir / "translations")
    command = XliffUpdateSourcesCommand(writer, reader, "en", [translations], ["en", "fr"])
    tester = command_tester(command, _NAME)

    code = await tester.execute(["--format", "xlf20"])

    assert code == ExitCode.SUCCESS
    assert [(catalogue.get_locale(), format_) for catalogue, format_, _ in writer.written] == [
        ("en", "xlf"),
        ("fr", "xlf"),
    ]
    for catalogue, _, options in writer.written:
        assert _source_metadata(catalogue, "messages") == {"hello": "Hello there"}
        assert options == {"path": translations, "default_locale": "en", "xliff_version": "2.0"}
    assert 'Updated 1 source tag for locale "fr".' in tester.display


async def test_an_icu_message_source_is_kept_under_its_own_domain(app_dir: Path) -> None:
    _ = _file(app_dir, _xliff1("en", "hello", "hello", "Hi {name}"), "messages+intl-icu.en.xlf")
    _ = _file(app_dir, _xliff1("fr", "hello", "hello", "Salut"), "messages+intl-icu.fr.xlf")
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    writer = _RecordingWriter()
    command = XliffUpdateSourcesCommand(
        writer, reader, "en", [str(app_dir / "translations")], ["fr"]
    )

    code = await command_tester(command, _NAME).execute([])

    assert code == ExitCode.SUCCESS
    [(catalogue, _, _)] = writer.written
    assert _source_metadata(catalogue, "messages+intl-icu") == {"hello": "Hi {name}"}
    assert _source_metadata(catalogue, "messages") == {}


async def test_a_message_without_metadata_gets_its_source_unless_untranslated_by_default(
    app_dir: Path,
) -> None:
    _ = _file(app_dir, _xliff1("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    _ = _file(app_dir, "hello: Bonjour !\nonly.fr: Seulement\n", "messages.fr.yml")
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    reader.add_loader("yml", YamlFileLoader())
    writer = _RecordingWriter()
    command = XliffUpdateSourcesCommand(
        writer, reader, "en", [str(app_dir / "translations")], ["fr"]
    )

    code = await command_tester(command, _NAME).execute([])

    assert code == ExitCode.SUCCESS
    [(catalogue, _, _)] = writer.written
    assert _source_metadata(catalogue, "messages") == {"hello": "Hello there"}


async def test_command_updates_xliff1_files(app_dir: Path) -> None:
    en = _file(app_dir, _xliff1("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    fr = _file(app_dir, _xliff1("fr", "hello", "hello", "Bonjour !"), "messages.fr.xlf")
    tester = _tester(app_dir, enabled_locales=["en", "fr"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert _has_source("Hello there", en)
    assert _has_source("Hello there", fr)


async def test_command_updates_xliff2_files(app_dir: Path) -> None:
    en = _file(app_dir, _xliff2("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    fr = _file(app_dir, _xliff2("fr", "hello", "hello", "Bonjour !"), "messages.fr.xlf")
    tester = _tester(app_dir, enabled_locales=["en", "fr"])

    code = await tester.execute(["--format", "xlf20"])

    assert code == ExitCode.SUCCESS
    assert 'version="2.0"' in fr.read_text(encoding="utf-8")
    assert _has_source("Hello there", en)
    assert _has_source("Hello there", fr)


async def test_command_updates_only_provided_locales(app_dir: Path) -> None:
    en = _file(app_dir, _xliff1("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    fr = _file(app_dir, _xliff1("fr", "hello", "hello", "Bonjour !"), "messages.fr.xlf")
    tester = _tester(app_dir, enabled_locales=["en", "fr"])

    code = await tester.execute(["--locales", "fr"])

    assert code == ExitCode.SUCCESS
    assert _has_source("hello", en)
    assert _has_source("Hello there", fr)


async def test_command_does_not_rewrite_files_when_sources_are_up_to_date(app_dir: Path) -> None:
    content = _xliff1("en", "hello", "Hello there", "Hello there")
    en = _file(app_dir, content, "messages.en.xlf")
    tester = _tester(app_dir, enabled_locales=["en"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert "already up-to-date" in tester.display
    assert en.read_text(encoding="utf-8") == content


async def test_command_updates_all_available_paths_by_default(app_dir: Path) -> None:
    other = app_dir / "other"
    other.mkdir()
    content = _xliff1("en", "hello", "hello", "Hello there")
    in_default = _file(app_dir, content, "messages.en.xlf")
    in_other = _file(app_dir, content, "messages.en.xlf", "other")
    tester = _tester(app_dir, [other], enabled_locales=["en"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert _has_source("Hello there", in_default)
    assert _has_source("Hello there", in_other)


async def test_command_updates_only_provided_paths(app_dir: Path) -> None:
    foo = app_dir / "foo"
    foo.mkdir()
    content = _xliff1("en", "hello", "hello", "Hello there")
    in_foo = _file(app_dir, content, "messages.en.xlf", "foo")
    in_default = _file(app_dir, content, "messages.en.xlf")
    tester = _tester(app_dir, enabled_locales=["en"])

    code = await tester.execute([str(foo)])

    assert code == ExitCode.SUCCESS
    assert _has_source("Hello there", in_foo)
    assert in_default.read_text(encoding="utf-8") == content


async def test_command_updates_all_domains_by_default(app_dir: Path) -> None:
    content = _xliff1("en", "hello", "hello", "Hello there")
    messages = _file(app_dir, content, "messages.en.xlf")
    others = _file(app_dir, content, "others.en.xlf")
    tester = _tester(app_dir)

    code = await tester.execute(["--locales", "en"])

    assert code == ExitCode.SUCCESS
    assert _has_source("Hello there", messages)
    assert _has_source("Hello there", others)


async def test_command_only_updates_provided_domains(app_dir: Path) -> None:
    content = _xliff1("en", "hello", "hello", "Hello there")
    messages = _file(app_dir, content, "messages.en.xlf")
    others = _file(app_dir, content, "others.en.xlf")
    tester = _tester(app_dir)

    code = await tester.execute(["--locales", "en", "--domains", "others"])

    assert code == ExitCode.SUCCESS
    assert _has_source("hello", messages)
    assert _has_source("Hello there", others)


async def test_an_icu_message_gets_its_source_in_its_own_file(app_dir: Path) -> None:
    _ = _file(app_dir, _xliff1("en", "hello", "hello", "Hi {name}"), "messages+intl-icu.en.xlf")
    fr = _file(app_dir, _xliff1("fr", "hello", "hello", "Salut {name}"), "messages+intl-icu.fr.xlf")
    tester = _tester(app_dir, enabled_locales=["fr"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert _has_source("Hi {name}", fr)
    assert not (app_dir / "translations" / "messages.fr.xlf").exists()


async def test_a_locale_without_messages_is_warned_about(app_dir: Path) -> None:
    _ = _file(app_dir, _xliff1("en", "hello", "hello", "Hello there"), "messages.en.xlf")
    tester = _tester(app_dir, enabled_locales=["de"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert 'No messages found for locale "de".' in tester.display


async def test_command_fails_if_format_is_not_supported(app_dir: Path) -> None:
    tester = _tester(app_dir)

    code = await tester.execute(["--format", "unknown"])

    assert code == ExitCode.INVALID
    assert 'Unknown format "unknown". Available formats are: "xlf12", "xlf20".' in " ".join(
        tester.display.split()
    )


async def test_command_fails_if_no_translation_path_is_available() -> None:
    tester = command_tester(
        XliffUpdateSourcesCommand(TranslationWriter(), TranslationReader(), "en", ()), _NAME
    )

    code = await tester.execute(["--locales", "en"])

    assert code == ExitCode.INVALID
    assert (
        "No paths given in arguments, and no default paths provided to the command."
    ) in " ".join(tester.display.split())


async def test_command_fails_if_no_locale_provided_and_no_enabled_locales_are_available() -> None:
    tester = command_tester(
        XliffUpdateSourcesCommand(TranslationWriter(), TranslationReader(), "en", ["some/path"]),
        _NAME,
    )

    code = await tester.execute([])

    assert code == ExitCode.INVALID
    assert (
        "No locales provided in --locales options and no defaults provided to the command."
    ) in " ".join(tester.display.split())

"""``debug:translation``: the messages code uses, compared with those translated.

The upstream cases come first, a bundle standing for a directory holding a ``translations``
folder and its code; completion is not ported, the console completing nothing. The rest pin
the refusal without code to search, ``--all`` and ``--domain``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from xtr_translation import IdentityTranslator, Translator
from xtr_translation.command import TranslationDebugCommand
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.extractor.extractor_interface import ExtractorInterface
from xtr_translation.reader.translation_reader_interface import TranslationReaderInterface

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping
    from os import PathLike
    from pathlib import Path

    from xtr_console import CommandTester
    from xtr_translation_contracts import TranslatorInterface

    from xtr_translation.message_catalogue import MessageCatalogue
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

pytestmark = pytest.mark.anyio

MISSING = TranslationDebugCommand.EXIT_CODE_MISSING
UNUSED = TranslationDebugCommand.EXIT_CODE_UNUSED
FALLBACK = TranslationDebugCommand.EXIT_CODE_FALLBACK


@final
class _FixedExtractor(ExtractorInterface):
    """Finds the same messages, in the default domain unless given by domain, wherever it looks."""

    def __init__(self, messages: Mapping[str, Mapping[str, str]]) -> None:
        self._messages = messages
        self.searched: list[str] = []

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        self.searched.append(str(resource))
        for domain, messages in self._messages.items():
            catalogue.add(messages, domain)

    @override
    def set_prefix(self, prefix: str) -> None:
        del prefix


@final
class _FixedReader(TranslationReaderInterface):
    """Reads the same messages, for every locale, out of any directory."""

    def __init__(self, messages: Mapping[str, str]) -> None:
        self._messages = messages

    @override
    def read(self, directory: str | PathLike[str], catalogue: MessageCatalogueInterface) -> None:
        catalogue.add(self._messages)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "translations").mkdir()
    (tmp_path / "src").mkdir()
    return tmp_path


def _tester(  # noqa: PLR0913 -- one parameter per upstream test knob
    project: Path,
    extracted: Mapping[str, str] | None = None,
    loaded: Mapping[str, str] | None = None,
    *,
    code_paths: tuple[str, ...] | None = None,
    bundles: Mapping[str, str] | None = None,
    translator: TranslatorInterface | None = None,
) -> CommandTester:
    if translator is None:
        fallback = Translator("fr")
        fallback.set_fallback_locales(["en"])
        translator = fallback
    command = TranslationDebugCommand(
        translator,
        _FixedReader(loaded or {}),
        _FixedExtractor({"messages": extracted or {}}),
        default_translations_path=str(project / "translations"),
        code_paths=(str(project / "src"),) if code_paths is None else code_paths,
        bundle_directories={"foo": str(project), "test": "test"} if bundles is None else bundles,
    )
    return command_tester(command, "debug:translation")


def test_the_exit_codes_are_upstream_bit_flags() -> None:
    assert (
        TranslationDebugCommand.EXIT_CODE_GENERAL_ERROR,
        MISSING,
        UNUSED,
        FALLBACK,
    ) == (64, 65, 66, 68)


async def test_messages_used_but_not_translated_are_missing(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"})

    code = await tester.execute(["en", "foo"])

    assert "missing" in tester.display
    assert code == MISSING


async def test_messages_translated_but_not_used_are_unused(project: Path) -> None:
    tester = _tester(project, {}, {"foo": "foo"})

    code = await tester.execute(["en", "foo"])

    assert "unused" in tester.display
    assert code == UNUSED


async def test_messages_equal_to_their_fallback_are_reported(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"}, {"foo": "foo"})

    code = await tester.execute(["fr", "foo"])

    assert "fallback" in tester.display
    assert code == FALLBACK


async def test_without_any_message_it_ends_in_a_general_error(project: Path) -> None:
    tester = _tester(project)

    code = await tester.execute(["fr", "test"])

    assert 'No defined or extracted messages for locale "fr"' in tester.display
    assert code == TranslationDebugCommand.EXIT_CODE_GENERAL_ERROR


async def test_the_default_directory_is_compared_with_the_code_paths(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"}, {"bar": "bar"})

    code = await tester.execute(["en"])

    assert "missing" in tester.display
    assert "unused" in tester.display
    assert code == MISSING | UNUSED


async def test_a_directory_is_read_for_its_translations_and_code(project: Path) -> None:
    custom = project / "customDir"
    (custom / "translations").mkdir(parents=True)
    extractor = _FixedExtractor({"messages": {"foo": "foo"}})
    command = TranslationDebugCommand(Translator("en"), _FixedReader({"bar": "bar"}), extractor)
    tester = command_tester(command, "debug:translation")

    code = await tester.execute(["en", str(custom)])

    assert code == MISSING | UNUSED
    assert extractor.searched == [str(custom)]


async def test_a_directory_without_translations_is_refused(project: Path) -> None:
    tester = _tester(project)

    with pytest.raises(InvalidArgumentError) as raised:
        _ = await tester.execute(["en", "dir"])

    assert str(raised.value) == '"dir/translations" is neither an enabled bundle nor a directory.'


async def test_only_missing_with_nothing_missing_succeeds(project: Path) -> None:
    tester = _tester(project, {}, {"foo": "foo"})

    code = await tester.execute(["en", "--only-missing"])

    assert code == ExitCode.SUCCESS


async def test_only_unused_with_nothing_unused_succeeds(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"})

    code = await tester.execute(["en", "--only-unused"])

    assert code == ExitCode.SUCCESS


async def test_markup_in_ids_and_messages_is_printed_as_written(project: Path) -> None:
    tester = _tester(
        project,
        {"[bold]key.extracted[/bold]": "[bold]extracted[/bold]"},
        {"[bold]key.loaded[/bold]": "[bold]loaded[/bold]"},
    )

    code = await tester.execute(["fr"])

    assert code == MISSING | UNUSED | FALLBACK
    assert "[bold]key.extracted[/bold]" in tester.display
    assert "[bold]key.loaded[/bold]" in tester.display
    assert tester.display.count("[bold]loaded[/bold]") == 2


async def test_without_code_to_search_it_names_the_setting(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"}, code_paths=(), bundles={})

    with pytest.raises(InvalidArgumentError) as raised:
        _ = await tester.execute(["en"])

    assert '"translation.code_paths"' in str(raised.value)


async def test_all_adds_every_bundle_to_the_application(project: Path) -> None:
    bundle = project / "bundle"
    (bundle / "translations").mkdir(parents=True)
    extractor = _FixedExtractor({"messages": {"foo": "foo"}})
    command = TranslationDebugCommand(
        Translator("en"),
        _FixedReader({"foo": "foo"}),
        extractor,
        bundle_directories={"bundle": str(bundle)},
    )

    code = await command_tester(command, "debug:translation").execute(["en", "--all"])

    assert code == ExitCode.SUCCESS
    assert extractor.searched == [str(bundle)]


async def test_the_domain_option_narrows_the_report_to_it(project: Path) -> None:
    extractor = _FixedExtractor({"messages": {"foo": "foo"}, "admin": {"bar": "bar"}})
    command = TranslationDebugCommand(
        Translator("en"), _FixedReader({}), extractor, code_paths=(str(project / "src"),)
    )
    tester = command_tester(command, "debug:translation")

    code = await tester.execute(["en", "--domain", "admin"])

    assert code == MISSING
    assert "bar" in tester.display
    assert "foo" not in tester.display


async def test_a_domain_without_messages_ends_in_a_general_error(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"})

    code = await tester.execute(["en", "--domain", "none"])

    assert 'No defined or extracted messages for locale "en" and domain "none"' in tester.display
    assert code == TranslationDebugCommand.EXIT_CODE_GENERAL_ERROR


async def test_long_messages_are_cut_in_the_preview(project: Path) -> None:
    tester = _tester(project, {"long": "x"}, {"long": "word " * 20})

    _ = await tester.execute(["en"])

    assert "word word word word word word word wo..." in tester.display


async def test_a_translator_without_fallbacks_shows_none(project: Path) -> None:
    tester = _tester(project, {"foo": "foo"}, {"foo": "foo"}, translator=IdentityTranslator())

    code = await tester.execute(["fr"])

    assert code == ExitCode.SUCCESS
    assert "Fallback Message Preview" not in tester.display

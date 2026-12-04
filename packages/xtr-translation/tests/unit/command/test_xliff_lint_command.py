"""``lint:xliff``: XLIFF files checked for syntax, schema and the locale their name carries.

The upstream cases come first; completion is not ported, the console completing nothing, and
neither are the hooks replacing how directories are listed and files found readable. The rest
pin standard input, the refusals and what a document type earns.
"""

from __future__ import annotations

import io
import json
import re
import sys
from typing import TYPE_CHECKING

import pytest
from xtr_console import Application, CommandTester, ExitCode, Verbosity

from tests.support.built_command import command_tester
from xtr_translation.command import XliffLintCommand
from xtr_translation.exception import InvalidArgumentError

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

_SYNTAX_ANNOTATION = re.compile(r"^::error file=.+,line=6,col=\d+::mismatched tag$", re.MULTILINE)


def _xliff(source: str = "note", target_language: str = "en") -> str:
    return (
        '<?xml version="1.0"?>\n'
        '<xliff version="1.2" xmlns="urn:oasis:names:tc:xliff:document:1.2">\n'
        f'    <file source-language="en" target-language="{target_language}" '
        'datatype="plaintext" original="file.ext">\n'
        "        <body>\n"
        '            <trans-unit id="note">\n'
        f"                <source>{source}</source>\n"
        "                <target>NOTE</target>\n"
        "            </trans-unit>\n"
        "        </body>\n"
        "    </file>\n"
        "</xliff>\n"
    )


def _xliff2(target_language: str) -> str:
    return (
        '<?xml version="1.0"?>\n'
        '<xliff xmlns="urn:oasis:names:tc:xliff:document:2.0" version="2.0" srcLang="en" '
        f'trgLang="{target_language}">\n'
        '    <file id="messages">\n'
        '        <unit id="hello">\n'
        "            <segment>\n"
        "                <source>Hello</source>\n"
        "                <target>Bonjour</target>\n"
        "            </segment>\n"
        "        </unit>\n"
        "    </file>\n"
        "</xliff>\n"
    )


def _file(directory: Path, content: str, name: str = "messages.en.xlf") -> str:
    path = directory / name
    _ = path.write_text(content)
    return str(path)


def _tester(*, require_strict_file_names: bool = True) -> CommandTester:
    return command_tester(XliffLintCommand(require_strict_file_names), "lint:xliff")


def _created_with_a_raw_name(name: bytes) -> bool:
    """Write an XLIFF file under a name of raw bytes; false when the filesystem refuses it."""
    try:
        with open(name, "w") as file:  # noqa: PTH123 -- pathlib takes no name made of bytes
            _ = file.write(_xliff())
    except OSError:
        return False
    return True


@pytest.fixture(autouse=True)
def _outside_github(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run every test as it runs on a workstation, wherever the suite runs."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)


async def test_a_correct_file_is_reported_ok(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff())], verbosity=Verbosity.VERBOSE)

    assert code == ExitCode.SUCCESS
    assert "OK" in tester.display


async def test_a_link_back_up_the_tree_is_not_walked_into(tmp_path: Path) -> None:
    _ = _file(tmp_path, _xliff())
    (tmp_path / "loop").symlink_to(tmp_path, target_is_directory=True)
    tester = _tester()

    code = await tester.execute([str(tmp_path)], verbosity=Verbosity.VERBOSE)

    assert code == ExitCode.SUCCESS
    assert tester.display.count("// OK in") == 1


async def test_correct_files_are_reported_ok(tmp_path: Path) -> None:
    first = _file(tmp_path, _xliff())
    second = _file(tmp_path, _xliff(), "other.en.xlf")
    tester = _tester()

    code = await tester.execute([first, second], verbosity=Verbosity.VERBOSE)

    assert code == ExitCode.SUCCESS
    assert "All 2 XLIFF files contain valid syntax." in tester.display


@pytest.mark.parametrize(
    ("strict", "pattern", "target_language", "fails"),
    [
        (False, "messages.{locale}.xlf", "en", False),
        (False, "messages.{locale}.xlf", "es", True),
        (False, "{locale}.messages.xlf", "en", False),
        (False, "{locale}.messages.xlf", "es", True),
        (True, "messages.{locale}.xlf", "en", False),
        (True, "messages.{locale}.xlf", "es", True),
        (True, "{locale}.messages.xlf", "en", True),
        (True, "{locale}.messages.xlf", "es", True),
    ],
)
async def test_strict_file_names_carry_the_locale_before_the_extension(
    tmp_path: Path, strict: bool, pattern: str, target_language: str, fails: bool
) -> None:
    file = _file(tmp_path, _xliff(target_language=target_language), pattern.format(locale="en"))
    tester = _tester(require_strict_file_names=strict)

    code = await tester.execute([file], verbosity=Verbosity.VERBOSE)

    assert code == (1 if fails else 0)
    assert (
        "[WARNING] 0 XLIFF files have valid syntax and 1 contain errors."
        if fails
        else "[OK] All 1 XLIFF files contain valid syntax."
    ) in tester.display


async def test_an_xliff2_target_language_matching_the_file_name_passes(tmp_path: Path) -> None:
    code = await _tester().execute([_file(tmp_path, _xliff2("en"))])

    assert code == ExitCode.SUCCESS


async def test_an_xliff2_target_language_not_matching_the_file_name_fails(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff2("fr"))])

    assert code == 1
    assert (
        'There is a mismatch between the language included in the file name ("messages.en.xlf") '
        'and the "fr" value used in the "trgLang" attribute of the file.'
    ) in " ".join(tester.display.split())


@pytest.mark.parametrize("content", [_xliff(), _xliff2("fr")])
async def test_content_without_a_file_name_has_no_name_to_mismatch(
    monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(content))
    tester = _tester()

    code = await tester.execute(["-", "--format", "json"])

    assert code == ExitCode.SUCCESS
    assert json.loads(tester.display) == [{"file": "", "valid": True, "messages": []}]


async def test_incorrect_xml_syntax_fails_with_where_it_is(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff("note <target>"))])

    assert code == 1
    assert re.search(r"Line 6, Column \d+: mismatched tag", tester.display)


async def test_a_target_language_not_matching_the_file_name_fails(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff(target_language="es"))])

    assert code == 1
    assert (
        'There is a mismatch between the language included in the file name ("messages.en.xlf") '
        'and the "es" value used in the "target-language" attribute of the file.'
    ) in " ".join(tester.display.split())


async def test_markup_in_the_target_language_is_printed_as_written(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff(target_language="[bold]es"))])

    assert code == 1
    assert 'the "[bold]es" value used' in " ".join(tester.display.split())


async def test_markup_in_file_names_is_printed_as_written(tmp_path: Path) -> None:
    valid = _file(tmp_path, _xliff(), "a[bold].en.xlf")
    invalid = _file(tmp_path, _xliff(target_language="es"), "b[bold].en.xlf")
    tester = _tester()

    _ = await tester.execute([valid, invalid], verbosity=Verbosity.VERBOSE)

    display = " ".join(tester.display.split())
    assert f"// OK in {valid}" in display
    assert f"ERROR in {invalid}" in display
    assert 'the file name ("b[bold].en.xlf")' in display


async def test_the_json_format_lists_each_file_and_its_errors(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute(
        [_file(tmp_path, _xliff(target_language="[bold]es")), "--format", "json"]
    )

    assert code == 1
    assert json.loads(tester.display)[0]["messages"][0]["message"] == (
        'There is a mismatch between the language included in the file name ("messages.en.xlf") '
        'and the "[bold]es" value used in the "target-language" attribute of the file.'
    )


async def test_a_file_name_not_in_utf8_is_written_with_replacement_characters(
    tmp_path: Path,
) -> None:
    if not _created_with_a_raw_name(bytes(tmp_path) + b"/messages\xff.en.xlf"):
        pytest.skip("The filesystem does not take file names that are not UTF-8.")
    tester = _tester()

    code = await tester.execute([str(tmp_path), "--format", "json"])

    assert code == ExitCode.SUCCESS
    assert json.loads(tester.display) == [
        {"file": f"{tmp_path}/messages\ufffd.en.xlf", "valid": True, "messages": []}
    ]


async def test_the_target_language_is_matched_whatever_its_case(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute(
        [_file(tmp_path, _xliff(target_language="zh-cn"), "messages.zh_CN.xlf")]
    )

    assert code == ExitCode.SUCCESS
    assert "[OK] All 1 XLIFF files contain valid syntax." in tester.display


async def test_dashes_in_the_locale_of_the_name_and_the_target_language_match(
    tmp_path: Path,
) -> None:
    tester = _tester()

    code = await tester.execute(
        [_file(tmp_path, _xliff(target_language="en-GB"), "messages.en-GB.xlf")]
    )

    assert code == ExitCode.SUCCESS
    assert "[OK] All 1 XLIFF files contain valid syntax." in tester.display


async def test_a_file_that_cannot_be_read_is_refused(tmp_path: Path) -> None:
    missing = tmp_path / "messages.en.xlf"

    with pytest.raises(InvalidArgumentError) as raised:
        _ = await _tester().execute([str(missing)])

    assert str(raised.value) == f'File or directory "{missing}" is not readable.'


async def test_the_github_format_annotates_each_error(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff("note <target>")), "--format", "github"])

    assert code == 1
    assert _SYNTAX_ANNOTATION.search(tester.display)


async def test_running_in_github_actions_picks_the_github_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    tester = _tester()

    _ = await tester.execute([_file(tmp_path, _xliff("note <target>"))])

    assert _SYNTAX_ANNOTATION.search(tester.display)


async def test_a_document_type_is_refused_and_never_resolved(tmp_path: Path) -> None:
    content = _xliff().replace(
        "<xliff ",
        '<!DOCTYPE xliff [<!ENTITY xxe SYSTEM "http://127.0.0.1:1/payload.dtd">]>\n<xliff ',
        1,
    )
    tester = _tester()

    code = await tester.execute([_file(tmp_path, content)])

    assert code == 1
    assert "Document types are not allowed." in tester.display


async def test_malformed_content_on_standard_input_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("<xliff><file></xliff>"))
    tester = _tester()

    code = await tester.execute(["-"])

    assert code == 1
    assert "ERROR" in tester.display
    assert "mismatched tag" in tester.display


async def test_empty_content_is_valid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("  \n"))

    code = await _tester().execute(["-"])

    assert code == ExitCode.SUCCESS


async def test_without_a_file_name_the_command_is_refused() -> None:
    with pytest.raises(InvalidArgumentError) as raised:
        _ = await _tester().execute([])

    assert str(raised.value) == "Please provide a filename or pipe file content to STDIN."


async def test_an_unknown_format_is_refused_before_anything_is_read(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff()), "--format", "xml"])

    assert code == ExitCode.INVALID
    assert "--format" in tester.display + tester.error_display


async def test_a_directory_is_searched_for_xliff_files_only(tmp_path: Path) -> None:
    nested = tmp_path / "nested"
    nested.mkdir()
    _ = _file(nested, _xliff())
    _ = _file(tmp_path, _xliff(), "messages.en.xliff")
    _ = _file(tmp_path, "not xml at all", "messages.en.yaml")
    tester = _tester()

    code = await tester.execute([str(tmp_path)])

    assert code == ExitCode.SUCCESS
    assert "All 2 XLIFF files contain valid syntax." in tester.display


async def test_an_unsupported_version_is_reported_as_an_error_of_its_file(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute([_file(tmp_path, _xliff().replace('"1.2"', '"3.0"', 1))])

    assert code == 1
    assert 'No support implemented for loading XLIFF version "3.0".' in tester.display


async def test_a_schema_error_is_reported_with_where_it_is(tmp_path: Path) -> None:
    tester = _tester()

    code = await tester.execute(
        [_file(tmp_path, _xliff().replace("<target>NOTE</target>", "<bogus/>"))]
    )

    assert code == 1
    # The schema points at the element whose content is wrong: the unit holding the stray one.
    assert re.search(r"Line 5, Column 13: Unexpected child with tag", tester.display)


async def test_built_bare_it_runs_without_a_container(tmp_path: Path) -> None:
    tester = CommandTester(Application(catch_exceptions=False), "lint:xliff")

    code = await tester.execute([_file(tmp_path, _xliff())])

    assert code == ExitCode.SUCCESS

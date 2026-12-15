"""``lint:jinja``: template files checked for syntax, and the errors shown where they are."""

from __future__ import annotations

import io
import json
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

import jinja2
import pytest
from xtr_console import ConsoleStyle, ExitCode, Verbosity

from tests.fixtures.jinja_fixture_bundle import FixtureBundle
from tests.support.console_kernel import console_kernel, running
from xtr_jinja.command.lint_command import _annotate, _show_error

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio

_BUNDLE_TEMPLATES = Path(FixtureBundle().get_path()) / "templates"

_BROKEN = "first\nsecond\n{% if %}\nfourth\nfifth\nsixth\n"


async def _run(
    project_dir: Path, args: Sequence[str] = (), verbosity: Verbosity = Verbosity.NORMAL
) -> tuple[int, str]:
    """Run ``lint:jinja`` with ``args`` in an application whose project is ``project_dir``."""
    kernel = console_kernel(project_dir, lambda config: replace(config, cache=False))
    async with running(kernel, "lint:jinja") as tester:
        code = await tester.execute(args, verbosity=verbosity)
    return code, tester.display


def _template(project_dir: Path, name: str, source: str = "{{ value }}") -> Path:
    path = project_dir / "templates" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text(source, encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def _outside_github(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run every test as it runs on a workstation, wherever the suite runs."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)


async def test_a_directory_of_valid_templates_passes(tmp_path: Path) -> None:
    _ = _template(tmp_path, "page.html.j2")
    _ = _template(tmp_path, "mail/welcome.txt.jinja")

    code, display = await _run(tmp_path, [str(tmp_path / "templates")])

    assert code == ExitCode.SUCCESS
    assert "All 2 template files contain valid syntax." in display


async def test_a_file_not_named_as_a_template_is_left_out_of_a_directory(tmp_path: Path) -> None:
    _ = _template(tmp_path, "page.html.j2")
    _ = _template(tmp_path, "notes.md", "{% if %}")

    code, display = await _run(tmp_path, [str(tmp_path / "templates")])

    assert code == ExitCode.SUCCESS
    assert "All 1 template files contain valid syntax." in display


async def test_a_file_named_on_the_command_line_is_linted_whatever_its_name(
    tmp_path: Path,
) -> None:
    notes = _template(tmp_path, "notes.md", "{% if %}")

    code, _ = await _run(tmp_path, [str(notes)])

    assert code == ExitCode.FAILURE


async def test_a_syntax_error_fails_with_its_line_and_what_surrounds_it(tmp_path: Path) -> None:
    broken = _template(tmp_path, "broken.html.j2", _BROKEN)

    code, display = await _run(tmp_path, [str(broken)])

    lines = [line.rstrip() for line in display.splitlines()]
    assert code == ExitCode.FAILURE
    assert lines[lines.index(f" ERROR  in {broken} (line 3)") + 1 :][:6] == [
        "     1      first",
        "     2      second",
        " >>  3      {% if %}",
        " >> Expected an expression, got 'end of statement block'",
        "     4      fourth",
        "     5      fifth",
    ]
    assert "0 template files have valid syntax and 1 contain errors." in display


async def test_an_unknown_filter_fails(tmp_path: Path) -> None:
    page = _template(tmp_path, "page.html.j2", "{{ value|nothing_is_named_so }}")

    code, display = await _run(tmp_path, [str(page)])

    assert code == ExitCode.FAILURE
    assert "No filter named 'nothing_is_named_so'." in display


async def test_a_valid_file_is_reported_ok_when_verbose(tmp_path: Path) -> None:
    page = _template(tmp_path, "page.html.j2")

    _, display = await _run(tmp_path, [str(page)], Verbosity.VERBOSE)

    assert f"// OK in {page}" in display


async def test_content_piped_to_standard_input_is_linted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("{% if %}"))

    code, display = await _run(tmp_path, ["-"])

    assert code == ExitCode.FAILURE
    assert " ERROR  in Standard Input (line 1)" in display


async def test_a_namespace_lints_every_directory_of_it(tmp_path: Path) -> None:
    _ = _template(tmp_path, "bundles/fixture/extra.html.j2", "{% if %}")

    code, display = await _run(tmp_path, ["@fixture"])

    assert code == ExitCode.FAILURE
    assert "2 template files have valid syntax and 1 contain errors." in display


async def test_a_directory_of_a_namespace_is_linted(tmp_path: Path) -> None:
    _ = _template(tmp_path, "bundles/fixture/mail/broken.html.j2", "{% if %}")
    _ = _template(tmp_path, "bundles/fixture/page.html.j2", "{% if %}")

    code, display = await _run(tmp_path, ["@fixture/mail"])

    assert code == ExitCode.FAILURE
    assert "0 template files have valid syntax and 1 contain errors." in display


async def test_a_namespace_without_directories_is_refused(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@nothing_is_named_so"])

    assert code == ExitCode.FAILURE
    assert 'No template paths configured for "@nothing_is_named_so" namespace' in display


async def test_a_directory_no_directory_of_the_namespace_has_is_refused(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@fixture/missing"])

    assert code == ExitCode.FAILURE
    assert 'File or directory "@fixture/missing" is not readable.' in display


async def test_a_path_climbing_out_of_a_namespace_is_refused(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles" / "fixture").mkdir(parents=True)
    _ = _template(tmp_path, "page.html.j2")

    code, display = await _run(tmp_path, ["@fixture/../.."])

    assert code == ExitCode.FAILURE
    assert '"@fixture/../.." reaches outside the directories of the "@fixture" namespace.' in (
        " ".join(display.split())
    )


async def test_a_file_that_is_not_utf8_is_reported_and_the_others_linted(tmp_path: Path) -> None:
    _ = _template(tmp_path, "page.html.j2")
    latin = tmp_path / "templates" / "latin.html.j2"
    _ = latin.write_bytes(b"first\ncaf\xe9 {{ value }}\n")

    code, display = await _run(tmp_path, [str(tmp_path / "templates")])

    assert code == ExitCode.FAILURE
    assert f" ERROR  in {latin} (line 2)" in display
    assert "1 template files have valid syntax and 1 contain errors." in display


async def test_the_json_format_reports_a_file_that_is_not_utf8(tmp_path: Path) -> None:
    page = _template(tmp_path, "page.html.j2")
    latin = tmp_path / "templates" / "latin.html.j2"
    _ = latin.write_bytes(b"first\ncaf\xe9 {{ value }}\n")

    code, display = await _run(tmp_path, [str(tmp_path / "templates"), "--format", "json"])

    checked = cast("list[dict[str, object]]", json.loads(display))
    assert code == ExitCode.FAILURE
    assert [(one["file"], one["valid"], one.get("line")) for one in checked] == [
        (str(latin), False, 2),
        (str(page), True, None),
    ]
    assert "0xe9" in str(checked[0]["message"])


async def test_a_file_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    missing = tmp_path / "missing.html.j2"

    code, display = await _run(tmp_path, [str(missing)])

    assert code == ExitCode.FAILURE
    assert f'File or directory "{missing}" is not readable.' in " ".join(display.split())


async def test_without_a_file_every_template_directory_is_linted_each_file_once(
    tmp_path: Path,
) -> None:
    page = _template(tmp_path, "page.html.j2")
    # Read in the default directory, and in the namespace's override directory.
    override = _template(tmp_path, "bundles/fixture/hello.html.j2")

    _, display = await _run(tmp_path, ["--format", "json"])

    checked = cast("list[dict[str, object]]", json.loads(display))
    linted = [str(one["file"]) for one in checked]
    assert sorted(set(linted)) == sorted(linted)
    assert {
        str(page),
        str(override),
        str(_BUNDLE_TEMPLATES / "hello.html.j2"),
        str(_BUNDLE_TEMPLATES / "overridden.html.j2"),
    } <= set(linted)


async def test_an_excluded_directory_is_not_linted(tmp_path: Path) -> None:
    _ = _template(tmp_path, "page.html.j2")
    _ = _template(tmp_path, "drafts/broken.html.j2", "{% if %}")
    _ = _template(tmp_path, "mail/drafts/broken.html.j2", "{% if %}")

    code, display = await _run(tmp_path, [str(tmp_path / "templates"), "--excludes", "drafts"])

    assert code == ExitCode.SUCCESS
    assert "All 1 template files contain valid syntax." in display


async def test_the_json_format_lists_each_file_and_its_error(tmp_path: Path) -> None:
    page = _template(tmp_path, "page.html.j2")
    broken = _template(tmp_path, "broken.html.j2", _BROKEN)

    code, display = await _run(tmp_path, [str(page), str(broken), "--format", "json"])

    assert code == ExitCode.FAILURE
    assert json.loads(display) == [
        {"file": str(page), "valid": True},
        {
            "file": str(broken),
            "line": 3,
            "valid": False,
            "message": "Expected an expression, got 'end of statement block'",
        },
    ]


async def test_the_github_format_annotates_each_error(tmp_path: Path) -> None:
    broken = _template(tmp_path, "broken.html.j2", _BROKEN)

    code, display = await _run(tmp_path, [str(broken), "--format", "github"])

    assert code == ExitCode.FAILURE
    assert re.search(
        r"^::error file=.+broken\.html\.j2,line=3::Expected an expression, got 'end of statement"
        r" block'$",
        display,
        re.MULTILINE,
    )
    assert f" ERROR  in {broken} (line 3)" in display


async def test_running_in_github_actions_picks_the_github_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    broken = _template(tmp_path, "broken.html.j2", _BROKEN)

    _, display = await _run(tmp_path, [str(broken)])

    assert "::error file=" in display


async def test_an_unknown_format_is_refused(tmp_path: Path) -> None:
    code, _ = await _run(tmp_path, ["--format", "xml"])

    assert code == ExitCode.INVALID


def test_an_error_pointing_at_no_line_is_shown_without_context() -> None:
    output = io.StringIO()
    style = ConsoleStyle(output, io.StringIO(), width=200, decorated=False, interactive=False)
    error = jinja2.TemplateSyntaxError("Raised by an extension.", 0)

    _show_error(style, {"file": "page.html.j2", "source": "a\nb", "error": error}, error)

    assert [line.rstrip() for line in output.getvalue().splitlines()] == [
        " ERROR  in page.html.j2 (line 0)",
        " >> Raised by an extension.",
    ]


def test_an_error_pointing_at_no_line_annotates_the_file() -> None:
    output = io.StringIO()
    style = ConsoleStyle(output, io.StringIO(), width=200, decorated=False, interactive=False)

    _annotate(style, "a,b.html.j2", jinja2.TemplateSyntaxError("50% off\nnow", 0))

    assert output.getvalue().strip() == "::error file=a%2Cb.html.j2::50%25 off%0Anow"


async def test_the_bundle_templates_lint_clean(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, [str(_BUNDLE_TEMPLATES)])

    assert code == ExitCode.SUCCESS
    assert "All 2 template files contain valid syntax." in display


async def test_the_templates_this_package_ships_lint_clean_without_the_web_profiler(
    tmp_path: Path,
) -> None:
    code, display = await _run(tmp_path, ["@jinja"])

    assert code == ExitCode.SUCCESS, display

"""``debug:jinja``: what the environment offers templates, and where it reads them from."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode

from tests.fixtures.jinja_fixture_bundle import FixtureBundle
from tests.support.console_kernel import console_kernel, running

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio

_BUNDLE_TEMPLATES = str(Path(FixtureBundle().get_path()) / "templates")


async def _run(project_dir: Path, args: Sequence[str] = ()) -> tuple[int, str]:
    """Run ``debug:jinja`` with ``args`` in an application whose project is ``project_dir``."""
    kernel = console_kernel(
        project_dir, lambda config: replace(config, globals={"site": "Bookshop"}, cache=False)
    )
    async with running(kernel, "debug:jinja") as tester:
        code = await tester.execute(args)
    return code, tester.display


def _override(project_dir: Path, name: str) -> Path:
    path = project_dir / "templates" / "bundles" / "fixture" / name
    path.parent.mkdir(parents=True)
    _ = path.write_text("the application's copy", encoding="utf-8")
    return path


async def test_a_filter_is_listed_with_what_it_takes_besides_its_value(tmp_path: Path) -> None:
    code, display = await _run(tmp_path)

    assert code == ExitCode.SUCCESS
    assert " * truncate(length=255, killwords=False, end='...', leeway=None)" in display


async def test_a_filter_taking_nothing_besides_its_value_is_listed_by_name(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert " * upper\n" in display


async def test_a_function_is_listed_with_its_parameters(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert " * joiner(sep=', ')" in display


async def test_a_function_whose_parameters_cannot_be_read_says_so(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert " * range(unknown?)" in display


async def test_a_test_is_listed_by_name(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert " * defined\n" in display


async def test_a_global_is_listed_with_its_value(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert ' * site = "Bookshop"' in display


async def test_an_object_global_is_listed_by_its_class(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert " * app = object(xtr_jinja.app_variable.AppVariable)" in display


async def test_every_namespace_is_listed_with_its_directories(tmp_path: Path) -> None:
    _, display = await _run(tmp_path)

    assert "Loader Paths" in display
    assert "@fixture" in display
    assert "templates/bundles/fixture/" in display
    assert f"{_BUNDLE_TEMPLATES}/" in display


async def test_the_filter_option_keeps_the_entries_naming_it(tmp_path: Path) -> None:
    _, display = await _run(tmp_path, ["--filter", "trunc"])

    assert "truncate(" in display
    assert "upper" not in display
    assert "Loader Paths" not in display


async def test_the_json_format_holds_every_entry_and_the_loader_paths(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["--format", "json"])

    assert code == ExitCode.SUCCESS
    assert json.loads(display)["filters"]["truncate"] == [
        "length=255",
        "killwords=False",
        "end='...'",
        "leeway=None",
    ]
    assert json.loads(display)["functions"]["range"] is None
    assert "defined" in json.loads(display)["tests"]
    assert json.loads(display)["globals"]["site"] == "Bookshop"
    assert json.loads(display)["globals"]["app"] == "object(xtr_jinja.app_variable.AppVariable)"
    assert json.loads(display)["loader_paths"]["@fixture"] == [
        "templates/bundles/fixture",
        _BUNDLE_TEMPLATES,
    ]
    assert "warnings" not in json.loads(display)


async def test_the_json_format_of_a_filter_matching_nothing_is_empty(tmp_path: Path) -> None:
    _, display = await _run(tmp_path, ["--format", "json", "--filter", "nothing-is-named-so"])

    assert json.loads(display) == {}


async def test_an_override_directory_naming_no_bundle_is_warned_about(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles" / "fixtur").mkdir(parents=True)

    _, display = await _run(tmp_path)

    assert (
        'Path "templates/bundles/fixtur" not matching any bundle found, did you mean "fixture"?'
        in " ".join(display.split())
    )


async def test_the_json_format_holds_the_warnings(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles" / "unknown").mkdir(parents=True)

    _, display = await _run(tmp_path, ["--format", "json"])

    assert json.loads(display)["warnings"] == [
        'Path "templates/bundles/unknown" not matching any bundle found'
    ]


async def test_a_name_shows_the_file_it_matches_and_the_copies_it_overrides(
    tmp_path: Path,
) -> None:
    _ = _override(tmp_path, "overridden.html.j2")

    code, display = await _run(tmp_path, ["@fixture/overridden.html.j2"])

    assert code == ExitCode.SUCCESS
    matched = display.index("Matched File")
    overridden = display.index("Overridden Files")
    configured = display.index("Configured Paths")
    assert "templates/bundles/fixture/overridden.html.j2" in display[matched:overridden]
    assert f"* {_BUNDLE_TEMPLATES}/overridden.html.j2" in display[overridden:configured]
    assert "@fixture" in display[configured:]


async def test_the_json_format_of_a_name_holds_its_files_and_its_namespace_paths(
    tmp_path: Path,
) -> None:
    _ = _override(tmp_path, "overridden.html.j2")

    _, display = await _run(tmp_path, ["@fixture/overridden.html.j2", "--format", "json"])

    assert json.loads(display) == {
        "matched_file": "templates/bundles/fixture/overridden.html.j2",
        "overridden_files": [f"{_BUNDLE_TEMPLATES}/overridden.html.j2"],
        "loader_paths": {"@fixture": ["templates/bundles/fixture", _BUNDLE_TEMPLATES]},
    }


async def test_a_name_matching_no_file_suggests_close_ones_and_fails(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@fixture/helo.html.j2"])

    flat = " ".join(display.split())
    assert code == ExitCode.FAILURE
    assert 'Template name "@fixture/helo.html.j2" not found' in flat
    assert "Did you mean this? @fixture/hello.html.j2" in flat


async def test_the_json_format_of_a_name_matching_no_file_says_so_and_fails(
    tmp_path: Path,
) -> None:
    code, display = await _run(tmp_path, ["missing.html.j2", "--format", "json"])

    assert code == ExitCode.FAILURE
    assert json.loads(display)["matched_file"] == 'Template name "missing.html.j2" not found'


async def test_a_name_in_an_unknown_namespace_suggests_close_namespaces(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@fixtur/hello.html.j2"])

    flat = " ".join(display.split())
    assert code == ExitCode.FAILURE
    assert 'No template paths configured for "@fixtur" namespace' in flat
    assert "@fixture" in flat


async def test_a_name_in_a_namespace_close_to_none_shows_every_namespace(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@zzzzzz/hello.html.j2"])

    configured = display.index("Configured Paths")
    assert code == ExitCode.FAILURE
    assert 'No template paths configured for "@zzzzzz" namespace' in display[configured:]
    assert "@fixture" in display[configured:]


async def test_a_single_match_shows_no_overridden_file(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@fixture/hello.html.j2"])

    assert code == ExitCode.SUCCESS
    assert f"{_BUNDLE_TEMPLATES}/hello.html.j2" in display
    assert "Overridden Files" not in display


async def test_a_malformed_name_is_refused(tmp_path: Path) -> None:
    code, display = await _run(tmp_path, ["@fixture"])

    assert code == ExitCode.FAILURE
    assert 'Malformed namespaced template name "@fixture"' in " ".join(display.split())


async def test_an_unknown_format_is_refused(tmp_path: Path) -> None:
    code, _ = await _run(tmp_path, ["--format", "xml"])

    assert code == ExitCode.INVALID

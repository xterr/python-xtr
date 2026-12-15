from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_jinja.command._template_files import TemplateFiles
from xtr_jinja.loader import FilesystemLoader

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path


def _write(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text("", encoding="utf-8")
    return path


def _files(
    project_dir: Path, loader: FilesystemLoader, excludes: Sequence[str] = ()
) -> TemplateFiles:
    return TemplateFiles(loader, str(project_dir), ("*.j2",), excludes)


def _shop(project_dir: Path) -> FilesystemLoader:
    loader = FilesystemLoader(["templates"], root_path=str(project_dir))
    loader.set_paths(["templates/bundles/shop", "vendor/shop"], "shop")
    return loader


def test_a_file_names_itself(tmp_path: Path) -> None:
    notes = _write(tmp_path / "notes.md")

    assert _files(tmp_path, _shop(tmp_path)).named([str(notes)]) == [notes]


def test_a_directory_names_the_templates_under_it_sorted(tmp_path: Path) -> None:
    second = _write(tmp_path / "templates" / "b" / "page.html.j2")
    first = _write(tmp_path / "templates" / "a.html.j2")
    _ = _write(tmp_path / "templates" / "notes.md")

    assert _files(tmp_path, _shop(tmp_path)).named([str(tmp_path / "templates")]) == [
        first,
        second,
    ]


def test_a_namespace_names_the_templates_of_every_directory_of_it(tmp_path: Path) -> None:
    override = _write(tmp_path / "templates" / "bundles" / "shop" / "page.html.j2")
    original = _write(tmp_path / "vendor" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).named(["@shop"]) == [override, original]


def test_a_template_of_a_namespace_is_named_in_every_directory_holding_it(tmp_path: Path) -> None:
    original = _write(tmp_path / "vendor" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).named(["@shop/page.html.j2"]) == [original]


def test_a_template_reached_twice_is_named_once(tmp_path: Path) -> None:
    override = _write(tmp_path / "templates" / "bundles" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).named(["@shop", str(override)]) == [override]


def test_every_template_of_every_namespace_is_named_once(tmp_path: Path) -> None:
    page = _write(tmp_path / "templates" / "page.html.j2")
    override = _write(tmp_path / "templates" / "bundles" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).every() == [page, override]


def test_a_directory_excluded_by_its_path_is_left_out(tmp_path: Path) -> None:
    kept = _write(tmp_path / "templates" / "drafts" / "page.html.j2")
    _ = _write(tmp_path / "templates" / "mail" / "drafts" / "page.html.j2")

    files = _files(tmp_path, _shop(tmp_path), excludes=["mail/drafts"])

    assert files.named([str(tmp_path / "templates")]) == [kept]


def test_a_readable_path_is_not_refused(tmp_path: Path) -> None:
    (tmp_path / "templates").mkdir()

    assert _files(tmp_path, _shop(tmp_path)).refusal(str(tmp_path / "templates")) is None


def test_a_namespace_holding_the_path_is_not_refused(tmp_path: Path) -> None:
    _ = _write(tmp_path / "vendor" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).refusal("@shop/page.html.j2") is None


def test_a_missing_path_is_refused(tmp_path: Path) -> None:
    missing = str(tmp_path / "missing")

    assert (
        _files(tmp_path, _shop(tmp_path)).refusal(missing)
        == f'File or directory "{missing}" is not readable.'
    )


def test_an_unknown_namespace_is_refused(tmp_path: Path) -> None:
    assert (
        _files(tmp_path, _shop(tmp_path)).refusal("@mail")
        == 'No template paths configured for "@mail" namespace'
    )


@pytest.mark.parametrize(
    "climbing",
    ["../../secret.html.j2", "..", "sub/../../../secret.html.j2", "page.html.j2\0"],
    ids=["up_twice", "up_once", "down_then_up", "nul_byte"],
)
def test_a_path_climbing_out_of_the_namespace_is_refused(tmp_path: Path, climbing: str) -> None:
    _ = _write(tmp_path / "secret.html.j2")
    _ = _write(tmp_path / "vendor" / "shop" / "sub" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).refusal(f"@shop/{climbing}") == (
        f'"@shop/{climbing}" reaches outside the directories of the "@shop" namespace.'
    )


def test_an_absolute_path_within_a_namespace_is_refused(tmp_path: Path) -> None:
    secret = _write(tmp_path / "secret.html.j2")
    _ = _write(tmp_path / "vendor" / "shop" / "page.html.j2")

    assert _files(tmp_path, _shop(tmp_path)).refusal(f"@shop/{secret}") == (
        f'"@shop/{secret}" reaches outside the directories of the "@shop" namespace.'
    )


def test_a_path_no_directory_of_the_namespace_holds_is_refused(tmp_path: Path) -> None:
    assert (
        _files(tmp_path, _shop(tmp_path)).refusal("@shop/page.html.j2")
        == 'File or directory "@shop/page.html.j2" is not readable.'
    )

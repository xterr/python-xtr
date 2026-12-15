from __future__ import annotations

import os
from pathlib import Path

from xtr_jinja.command._project_paths import ProjectPaths, close_matches, table_rows
from xtr_jinja.loader import FilesystemLoader


def _paths(project_dir: Path, loader: FilesystemLoader | None = None) -> ProjectPaths:
    return ProjectPaths(FilesystemLoader() if loader is None else loader, str(project_dir))


def test_a_path_under_the_project_is_shown_relative_to_it(tmp_path: Path) -> None:
    assert _paths(tmp_path).relative(tmp_path / "templates" / "page.html.j2") == str(
        Path("templates") / "page.html.j2"
    )


def test_a_path_outside_the_project_is_shown_as_it_is(tmp_path: Path) -> None:
    assert _paths(tmp_path / "project").relative("/srv/templates") == "/srv/templates"


def test_a_relative_path_is_shown_as_it_is(tmp_path: Path) -> None:
    assert _paths(tmp_path).relative("templates") == "templates"


def test_every_namespace_is_keyed_as_a_template_names_it(tmp_path: Path) -> None:
    loader = FilesystemLoader([str(tmp_path / "templates")])
    loader.set_paths(["/srv/shop"], "shop")

    assert _paths(tmp_path, loader).of() == {"(None)": ["templates"], "@shop": ["/srv/shop"]}


def test_one_namespace_is_shown_alone(tmp_path: Path) -> None:
    loader = FilesystemLoader([str(tmp_path / "templates")])
    loader.set_paths(["/srv/shop"], "shop")

    assert _paths(tmp_path, loader).of("shop") == {"@shop": ["/srv/shop"]}


def test_a_namespace_without_directories_shows_nothing(tmp_path: Path) -> None:
    assert _paths(tmp_path, FilesystemLoader(["templates"])).of("shop") == {}


def test_no_override_directory_warns_of_nothing(tmp_path: Path) -> None:
    assert _paths(tmp_path).stray_overrides("templates", ["shop"]) == []


def test_an_override_directory_of_an_active_bundle_warns_of_nothing(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles" / "shop").mkdir(parents=True)

    assert _paths(tmp_path).stray_overrides("templates", ["shop"]) == []


def test_an_override_file_is_not_an_override_directory(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles").mkdir(parents=True)
    _ = (tmp_path / "templates" / "bundles" / "notes.txt").write_text("", encoding="utf-8")

    assert _paths(tmp_path).stray_overrides("templates", ["shop"]) == []


def test_an_override_directory_close_to_several_bundles_lists_them(tmp_path: Path) -> None:
    (tmp_path / "templates" / "bundles" / "shops").mkdir(parents=True)

    warnings = _paths(tmp_path).stray_overrides(str(tmp_path / "templates"), ["shop", "shopx"])

    shops = Path("templates") / "bundles" / "shops"
    assert warnings == [
        (
            f'Path "{shops}" not matching any bundle found, '
            "did you mean one of these:\n  - shop\n  - shopx"
        )
    ]


def test_a_namespace_of_several_directories_is_set_apart() -> None:
    rows = table_rows({"(None)": ["templates"], "@shop": ["a", "b"], "@!shop": ["b"]})

    assert rows == [
        ("(None)", f"templates{os.sep}"),
        ("", ""),
        ("@shop", f"a{os.sep}"),
        ("", f"b{os.sep}"),
        ("", ""),
        ("@!shop", f"b{os.sep}"),
    ]


def test_two_namespaces_of_several_directories_share_one_gap() -> None:
    rows = table_rows({"@a": ["1", "2"], "@b": ["3", "4"]})

    assert rows == [
        ("@a", f"1{os.sep}"),
        ("", f"2{os.sep}"),
        ("", ""),
        ("@b", f"3{os.sep}"),
        ("", f"4{os.sep}"),
    ]


def test_a_close_match_differs_by_at_most_a_third() -> None:
    assert close_matches("helo.html.j2", ["hello.html.j2", "overridden.html.j2"]) == [
        "hello.html.j2"
    ]

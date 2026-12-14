from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_jinja.command._looked_up_template import LookedUpTemplate
from xtr_jinja.command._project_paths import ProjectPaths
from xtr_jinja.loader import FilesystemLoader

if TYPE_CHECKING:
    from pathlib import Path


def _write(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text("", encoding="utf-8")


def _find(name: str, loader: FilesystemLoader, project_dir: Path) -> LookedUpTemplate:
    found = LookedUpTemplate.find(name, loader, ProjectPaths(loader, str(project_dir)))
    assert found is not None
    return found


def test_a_namespaced_name_without_a_path_is_malformed(tmp_path: Path) -> None:
    loader = FilesystemLoader()

    assert LookedUpTemplate.find("@shop/", loader, ProjectPaths(loader, str(tmp_path))) is None


def test_a_name_without_a_namespace_reads_from_the_main_one(tmp_path: Path) -> None:
    assert _find("page.html.j2", FilesystemLoader(), tmp_path).namespace == "__main__"


def test_a_single_match_is_described_without_overridden_files(tmp_path: Path) -> None:
    _write(tmp_path / "templates" / "page.html.j2")
    loader = FilesystemLoader(["templates"], root_path=str(tmp_path))

    assert _find("page.html.j2", loader, tmp_path).described() == {
        "matched_file": "templates/page.html.j2",
        "loader_paths": {"(None)": ["templates"]},
    }


def test_close_names_of_the_main_namespace_leave_namespaced_ones_out(tmp_path: Path) -> None:
    _write(tmp_path / "templates" / "page.html.j2")
    _write(tmp_path / "shop" / "page.html.j2")
    loader = FilesystemLoader([str(tmp_path / "templates")])
    loader.set_paths([str(tmp_path / "shop")], "shop")

    assert _find("pag.html.j2", loader, tmp_path).close_names() == ["page.html.j2"]


def test_close_names_of_a_namespace_carry_it(tmp_path: Path) -> None:
    _write(tmp_path / "shop" / "page.html.j2")
    loader = FilesystemLoader()
    loader.set_paths([str(tmp_path / "shop")], "shop")

    assert _find("@shop/pag.html.j2", loader, tmp_path).close_names() == ["@shop/page.html.j2"]


def test_an_application_without_template_directories_is_told_so(tmp_path: Path) -> None:
    looked_up = _find("page.html.j2", FilesystemLoader(), tmp_path)

    assert looked_up.unconfigured() == "No template paths configured for your application"


def test_the_main_namespace_has_no_close_namespace(tmp_path: Path) -> None:
    loader = FilesystemLoader()
    loader.set_paths(["shop"], "__mai")

    assert _find("page.html.j2", loader, tmp_path).close_namespaces() == []


def test_an_unknown_namespace_is_told_so_with_close_ones(tmp_path: Path) -> None:
    loader = FilesystemLoader()
    loader.set_paths(["shop"], "shop")
    looked_up = _find("@shp/page.html.j2", loader, tmp_path)

    assert looked_up.unconfigured() == 'No template paths configured for "@shp" namespace'
    assert looked_up.close_namespaces() == ["@shop"]

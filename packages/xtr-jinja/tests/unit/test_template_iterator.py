from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_jinja.loader import FilesystemLoader
from xtr_jinja.template_iterator import TemplateIterator

if TYPE_CHECKING:
    from pathlib import Path

_PATTERNS = ("*.j2", "*.jinja")


def _write(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text("", encoding="utf-8")


def test_it_names_every_template_matching_a_pattern(tmp_path: Path) -> None:
    _write(tmp_path / "app" / "page.html.j2")
    _write(tmp_path / "app" / "mail" / "welcome.txt.jinja")
    _write(tmp_path / "app" / "notes.md")

    assert list(TemplateIterator(FilesystemLoader([str(tmp_path / "app")]), _PATTERNS)) == [
        "mail/welcome.txt.jinja",
        "page.html.j2",
    ]


def test_a_pattern_is_matched_against_the_file_name_alone(tmp_path: Path) -> None:
    _write(tmp_path / "app" / "mail" / "welcome.txt.j2")

    loader = FilesystemLoader([str(tmp_path / "app")])

    assert list(TemplateIterator(loader, ["welcome.*"])) == ["mail/welcome.txt.j2"]


def test_a_bundle_template_is_named_once_under_its_namespace(tmp_path: Path) -> None:
    _write(tmp_path / "bundle" / "hello.html.j2")
    loader = FilesystemLoader()
    loader.set_paths([str(tmp_path / "override"), str(tmp_path / "bundle")], "shop")
    loader.set_paths([str(tmp_path / "bundle")], "!shop")

    assert list(TemplateIterator(loader, _PATTERNS)) == ["@shop/hello.html.j2"]


def test_an_overridden_template_is_named_for_each_copy(tmp_path: Path) -> None:
    _write(tmp_path / "templates" / "bundles" / "shop" / "hello.html.j2")
    _write(tmp_path / "bundle" / "hello.html.j2")
    loader = FilesystemLoader([str(tmp_path / "templates")])
    loader.set_paths(
        [str(tmp_path / "templates" / "bundles" / "shop"), str(tmp_path / "bundle")], "shop"
    )
    loader.set_paths([str(tmp_path / "bundle")], "!shop")

    # The application's copy goes by the namespace's name rather than by its path; the bundle's
    # own copy is reachable by the bundle-only namespace alone.
    assert list(TemplateIterator(loader, _PATTERNS)) == [
        "@shop/hello.html.j2",
        "@!shop/hello.html.j2",
    ]


def test_a_directory_that_does_not_exist_names_nothing(tmp_path: Path) -> None:
    assert list(TemplateIterator(FilesystemLoader([str(tmp_path / "missing")]), _PATTERNS)) == []


def test_a_template_added_after_it_was_built_is_named(tmp_path: Path) -> None:
    iterator = TemplateIterator(FilesystemLoader([str(tmp_path / "app")]), _PATTERNS)

    _write(tmp_path / "app" / "page.html.j2")

    assert list(iterator) == ["page.html.j2"]

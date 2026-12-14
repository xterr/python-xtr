from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest
from jinja2 import Environment, TemplateNotFound

from xtr_jinja.loader import FilesystemLoader

if TYPE_CHECKING:
    from pathlib import Path

_MAIN = FilesystemLoader.MAIN_NAMESPACE


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text(text, encoding="utf-8")
    return path


def _source(loader: FilesystemLoader, name: str) -> str:
    source, _, _ = loader.get_source(Environment(autoescape=True), name)
    return source


@pytest.fixture
def bundle_dir(tmp_path: Path) -> Path:
    _ = _write(tmp_path / "bundle" / "page.html", "bundle page")
    _ = _write(tmp_path / "bundle" / "only_in_bundle.html", "bundle only")
    return tmp_path / "bundle"


@pytest.fixture
def override_dir(tmp_path: Path) -> Path:
    _ = _write(tmp_path / "override" / "page.html", "override page")
    return tmp_path / "override"


@pytest.fixture
def bundle_loader(bundle_dir: Path, override_dir: Path) -> FilesystemLoader:
    loader = FilesystemLoader()
    loader.set_paths([str(override_dir), str(bundle_dir)], "ns")
    loader.set_paths([str(bundle_dir)], "!ns")
    return loader


def test_the_override_directory_wins_over_the_bundle_directory(
    bundle_loader: FilesystemLoader,
) -> None:
    assert _source(bundle_loader, "@ns/page.html") == "override page"


def test_a_template_the_override_directory_lacks_comes_from_the_bundle_directory(
    bundle_loader: FilesystemLoader,
) -> None:
    assert _source(bundle_loader, "@ns/only_in_bundle.html") == "bundle only"


def test_the_bang_namespace_reaches_the_bundle_copy(bundle_loader: FilesystemLoader) -> None:
    assert _source(bundle_loader, "@!ns/page.html") == "bundle page"


def test_a_plain_name_is_found_in_the_first_main_directory_holding_it(tmp_path: Path) -> None:
    _ = _write(tmp_path / "first" / "page.html", "first")
    _ = _write(tmp_path / "second" / "page.html", "second")
    loader = FilesystemLoader([str(tmp_path / "first"), str(tmp_path / "second")])

    assert _source(loader, "page.html") == "first"


def test_a_plain_name_falls_through_to_a_later_main_directory(tmp_path: Path) -> None:
    (tmp_path / "first").mkdir()
    _ = _write(tmp_path / "second" / "page.html", "second")
    loader = FilesystemLoader([str(tmp_path / "first"), str(tmp_path / "second")])

    assert _source(loader, "page.html") == "second"


def test_a_template_in_a_sub_directory_is_found_by_its_relative_path(tmp_path: Path) -> None:
    _ = _write(tmp_path / "tpl" / "mail" / "welcome.html", "welcome")
    loader = FilesystemLoader()
    loader.add_path(str(tmp_path / "tpl"), "ns")

    assert _source(loader, "@ns/mail/welcome.html") == "welcome"


@pytest.mark.parametrize(
    "name",
    ["@nope/page.html", "@ns", "@/page.html", "@ns/missing.html", "missing.html", "@ns/"],
    ids=["unknown-namespace", "no-slash", "empty-namespace", "missing", "missing-main", "no-path"],
)
def test_a_name_naming_no_registered_template_is_not_found(
    bundle_loader: FilesystemLoader, tmp_path: Path, name: str
) -> None:
    bundle_loader.add_path(str(tmp_path / "bundle"))

    with pytest.raises(TemplateNotFound):
        _ = _source(bundle_loader, name)


@pytest.mark.parametrize(
    "name",
    ["@ns/../secret.html", "../secret.html", "@ns/sub/../../secret.html"],
    ids=["namespaced", "main", "nested"],
)
def test_a_name_climbing_out_of_its_directory_is_not_found(tmp_path: Path, name: str) -> None:
    _ = _write(tmp_path / "secret.html", "secret")
    (tmp_path / "tpl" / "sub").mkdir(parents=True)
    loader = FilesystemLoader([str(tmp_path / "tpl")])
    loader.add_path(str(tmp_path / "tpl"), "ns")

    with pytest.raises(TemplateNotFound):
        _ = _source(loader, name)


@pytest.mark.parametrize("name", ["/page.html", "@ns//page.html"], ids=["main", "namespaced"])
def test_an_absolute_name_is_not_found_even_under_a_template_directory(
    tmp_path: Path, name: str
) -> None:
    _ = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])
    loader.add_path(str(tmp_path / "tpl"), "ns")

    with pytest.raises(TemplateNotFound):
        _ = _source(loader, name)


def test_an_absolute_name_does_not_reach_the_file_it_names(tmp_path: Path) -> None:
    secret = _write(tmp_path / "secret.html", "secret")
    loader = FilesystemLoader([str(tmp_path / "tpl")])

    with pytest.raises(TemplateNotFound):
        _ = _source(loader, str(secret))


def test_a_name_holding_a_nul_byte_is_not_found(tmp_path: Path) -> None:
    _ = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])

    with pytest.raises(TemplateNotFound):
        _ = _source(loader, "page.html\0")


def test_the_source_comes_with_the_file_it_was_read_from(tmp_path: Path) -> None:
    page = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])

    _, filename, _ = loader.get_source(Environment(autoescape=True), "page.html")

    assert filename == str(page)


def test_an_unchanged_template_is_up_to_date(tmp_path: Path) -> None:
    _ = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])

    _, _, uptodate = loader.get_source(Environment(autoescape=True), "page.html")

    assert uptodate()


def test_a_template_modified_on_disk_is_no_longer_up_to_date(tmp_path: Path) -> None:
    page = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])
    _, _, uptodate = loader.get_source(Environment(autoescape=True), "page.html")
    modified = page.stat().st_mtime

    os.utime(page, (modified + 10, modified + 10))

    assert not uptodate()


def test_a_template_deleted_from_disk_is_no_longer_up_to_date(tmp_path: Path) -> None:
    page = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl")])
    _, _, uptodate = loader.get_source(Environment(autoescape=True), "page.html")

    page.unlink()

    assert not uptodate()


def test_the_source_is_decoded_with_the_configured_encoding(tmp_path: Path) -> None:
    (tmp_path / "tpl").mkdir()
    _ = (tmp_path / "tpl" / "page.html").write_bytes("café".encode("latin-1"))
    loader = FilesystemLoader([str(tmp_path / "tpl")], encoding="latin-1")

    assert _source(loader, "page.html") == "café"


def test_a_directory_added_before_it_exists_is_searched_once_it_does(tmp_path: Path) -> None:
    loader = FilesystemLoader()
    loader.add_path(str(tmp_path / "later"), "ns")

    _ = _write(tmp_path / "later" / "page.html", "later")

    assert _source(loader, "@ns/page.html") == "later"


def test_a_relative_path_is_resolved_against_the_root_path(tmp_path: Path) -> None:
    _ = _write(tmp_path / "templates" / "page.html", "page")
    loader = FilesystemLoader(["templates"], root_path=str(tmp_path))

    assert _source(loader, "page.html") == "page"


def test_an_absolute_path_ignores_the_root_path(tmp_path: Path) -> None:
    _ = _write(tmp_path / "templates" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "templates")], root_path=str(tmp_path / "elsewhere"))

    assert _source(loader, "page.html") == "page"


def test_exists_is_true_for_a_template_it_can_load(bundle_loader: FilesystemLoader) -> None:
    assert bundle_loader.exists("@ns/page.html")


def test_exists_is_false_for_a_template_it_cannot_load(bundle_loader: FilesystemLoader) -> None:
    assert not bundle_loader.exists("@ns/missing.html")


def test_find_template_returns_the_file_the_name_resolves_to(
    bundle_loader: FilesystemLoader, override_dir: Path
) -> None:
    assert bundle_loader.find_template("@ns/page.html") == str(override_dir / "page.html")


@pytest.mark.parametrize(
    "name",
    ["@ns/missing.html", "@nope/page.html", "@ns", "@ns/../page.html", "/page.html", "page\0"],
    ids=["missing", "unknown-namespace", "no-slash", "climbing", "absolute", "nul"],
)
def test_find_template_is_none_for_a_name_it_cannot_load(
    bundle_loader: FilesystemLoader, name: str
) -> None:
    assert bundle_loader.find_template(name) is None


def test_find_all_templates_lists_every_copy_the_first_being_the_one_loaded(
    bundle_loader: FilesystemLoader, bundle_dir: Path, override_dir: Path
) -> None:
    assert bundle_loader.find_all_templates("@ns/page.html") == [
        str(override_dir / "page.html"),
        str(bundle_dir / "page.html"),
    ]


def test_find_all_templates_skips_a_directory_lacking_the_file(
    bundle_loader: FilesystemLoader, bundle_dir: Path
) -> None:
    assert bundle_loader.find_all_templates("@ns/only_in_bundle.html") == [
        str(bundle_dir / "only_in_bundle.html")
    ]


def test_find_all_templates_lists_a_directory_registered_twice_once(tmp_path: Path) -> None:
    page = _write(tmp_path / "tpl" / "page.html", "page")
    loader = FilesystemLoader([str(tmp_path / "tpl"), str(tmp_path / "tpl")])

    assert loader.find_all_templates("page.html") == [str(page)]


@pytest.mark.parametrize(
    "name", ["@ns/missing.html", "@ns/../page.html"], ids=["missing", "climbing"]
)
def test_find_all_templates_is_empty_for_a_name_it_cannot_load(
    bundle_loader: FilesystemLoader, name: str
) -> None:
    assert bundle_loader.find_all_templates(name) == []


def test_find_all_templates_resolves_a_relative_path_against_the_root_path(
    tmp_path: Path,
) -> None:
    page = _write(tmp_path / "templates" / "page.html", "page")
    loader = FilesystemLoader(["templates"], root_path=str(tmp_path))

    assert loader.find_all_templates("page.html") == [str(page)]


def test_list_templates_names_every_template_by_its_namespace(tmp_path: Path) -> None:
    _ = _write(tmp_path / "app" / "base.html", "")
    _ = _write(tmp_path / "app" / "mail" / "welcome.html", "")
    _ = _write(tmp_path / "override" / "page.html", "")
    _ = _write(tmp_path / "bundle" / "page.html", "")
    _ = _write(tmp_path / "bundle" / "parts" / "row.html", "")
    loader = FilesystemLoader([str(tmp_path / "app")])
    loader.set_paths([str(tmp_path / "override"), str(tmp_path / "bundle")], "ns")
    loader.set_paths([str(tmp_path / "bundle")], "!ns")

    assert loader.list_templates() == [
        "@!ns/page.html",
        "@!ns/parts/row.html",
        "@ns/page.html",
        "@ns/parts/row.html",
        "base.html",
        "mail/welcome.html",
    ]


def test_list_templates_skips_a_directory_that_does_not_exist(tmp_path: Path) -> None:
    _ = _write(tmp_path / "app" / "base.html", "")
    loader = FilesystemLoader([str(tmp_path / "missing"), str(tmp_path / "app")])

    assert loader.list_templates() == ["base.html"]


def test_list_templates_resolves_a_relative_path_against_the_root_path(tmp_path: Path) -> None:
    _ = _write(tmp_path / "templates" / "base.html", "")
    loader = FilesystemLoader(["templates"], root_path=str(tmp_path))

    assert loader.list_templates() == ["base.html"]


def test_paths_given_to_the_constructor_belong_to_the_main_namespace() -> None:
    loader = FilesystemLoader(["a", "b"])

    assert loader.get_paths() == ["a", "b"]


def test_a_loader_built_without_paths_has_no_namespace() -> None:
    assert FilesystemLoader().get_namespaces() == []


def test_get_namespaces_lists_namespaces_in_the_order_they_were_registered() -> None:
    loader = FilesystemLoader(["app"])
    loader.add_path("b", "second")
    loader.prepend_path("a", "first")

    assert loader.get_namespaces() == [_MAIN, "second", "first"]


def test_get_paths_of_an_unregistered_namespace_is_empty() -> None:
    assert FilesystemLoader(["app"]).get_paths("nope") == []


def test_add_path_puts_a_directory_last() -> None:
    loader = FilesystemLoader()
    loader.add_path("a", "ns")
    loader.add_path("b", "ns")

    assert loader.get_paths("ns") == ["a", "b"]


def test_prepend_path_puts_a_directory_first() -> None:
    loader = FilesystemLoader()
    loader.add_path("a", "ns")
    loader.prepend_path("b", "ns")

    assert loader.get_paths("ns") == ["b", "a"]


def test_set_paths_replaces_the_directories_of_a_namespace() -> None:
    loader = FilesystemLoader()
    loader.add_path("a", "ns")
    loader.set_paths(["b", "c"], "ns")

    assert loader.get_paths("ns") == ["b", "c"]


def test_set_paths_to_nothing_keeps_the_namespace_registered() -> None:
    loader = FilesystemLoader()
    loader.set_paths([], "ns")

    assert loader.get_namespaces() == ["ns"]


def test_get_paths_hands_back_a_copy() -> None:
    loader = FilesystemLoader(["a"])

    loader.get_paths().append("b")

    assert loader.get_paths() == ["a"]


@pytest.mark.anyio
async def test_an_async_environment_renders_the_override(bundle_loader: FilesystemLoader) -> None:
    environment = Environment(loader=bundle_loader, autoescape=True, enable_async=True)

    rendered = await environment.get_template("@ns/page.html").render_async()

    assert rendered == "override page"

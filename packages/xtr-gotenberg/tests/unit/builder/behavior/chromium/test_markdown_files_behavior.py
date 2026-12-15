from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Final, final, override

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.builder import AbstractFileBuilder, ArchivesBehavior, DownloadFromBehavior
from xtr_gotenberg.builder.behavior.chromium.markdown_files_behavior import (
    MarkdownFilesBehavior,
)
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_jinja import TemplateRendererInterface


@final
class _MarkdownBuilder(
    MarkdownFilesBehavior, ArchivesBehavior, DownloadFromBehavior, AbstractFileBuilder
):
    """Sends Markdown files alone, to the route printing them to PDF."""

    def __init__(self, assets_directory: Path) -> None:
        super().__init__(
            RecordingClient(), CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))
        )
        self._formatter: AssetBaseDirFormatter = AssetBaseDirFormatter(Path(), [assets_directory])

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/chromium/convert/markdown"

    @property
    @override
    def _template_renderer(self) -> TemplateRendererInterface | None:
        return None

    @property
    @override
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        return self._formatter


_STAND_INS: Final[Mapping[str, Callable[[_MarkdownBuilder], _MarkdownBuilder]]] = {
    "a download": lambda builder: builder.download_from(
        DownloadFrom("https://files.example.com/notes.md")
    ),
    "an archive": lambda builder: builder.archives(("notes.zip", b"PK")),
}
"""Each way of giving Markdown files Gotenberg finds among the files, which the builder cannot
see."""


def _markdown(tmp_path: Path, *names: str) -> _MarkdownBuilder:
    """A builder finding files in ``tmp_path``, each of ``names`` a file there."""
    for name in names:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        _ = file.write_text(f"# {name}", encoding="utf-8")
    return _MarkdownBuilder(tmp_path)


def _sent(builder: _MarkdownBuilder) -> tuple[MultipartFile, ...]:
    files = builder.build_payload().body.get("files", ())
    assert isinstance(files, tuple)
    return files


def test_markdown_files_are_found_in_the_asset_directories_and_sent_under_their_names(
    tmp_path: Path,
) -> None:
    builder = _markdown(tmp_path, "docs/intro.md", "notes.md").files("docs/intro.md", "notes.md")

    assert _sent(builder) == (
        MultipartFile(tmp_path / "docs" / "intro.md", "intro.md"),
        MultipartFile(tmp_path / "notes.md", "notes.md"),
    )


def test_a_markdown_file_given_by_an_absolute_path_is_sent_from_it(tmp_path: Path) -> None:
    notes = tmp_path / "notes.md"
    builder = _markdown(tmp_path, "notes.md")

    assert _sent(builder.files(notes)) == (MultipartFile(notes, "notes.md"),)


def test_markdown_files_given_again_take_the_place_of_those_given_before(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "intro.md", "notes.md").files("intro.md").files("notes.md")

    assert [file.filename for file in _sent(builder)] == ["notes.md"]


def test_no_markdown_file_given_sends_none(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "notes.md").files("notes.md").files()

    assert builder.build_payload().body == {}


def test_a_markdown_file_is_taken_whatever_the_case_of_its_extension(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "README.MD").files("README.MD")

    assert [file.filename for file in _sent(builder)] == ["README.MD"]


@pytest.mark.parametrize("name", ["notes.txt", "page.html", "README", "notes.md.bak"])
def test_a_file_that_is_no_markdown_is_refused_naming_it(tmp_path: Path, name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape(repr(name))):
        _ = _markdown(tmp_path, name).files(name)


def test_two_markdown_files_of_one_name_are_refused_naming_it(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "a/notes.md", "b/notes.md")

    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape("'notes.md'")):
        _ = builder.files("a/notes.md", "b/notes.md")


def test_the_same_markdown_file_given_twice_is_sent_once(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "notes.md").files("notes.md", tmp_path / "notes.md")

    assert _sent(builder) == (MultipartFile(tmp_path / "notes.md", "notes.md"),)


def test_a_refused_call_keeps_the_markdown_files_given_before(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "notes.md").files("notes.md")

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.files("missing.md")

    assert [file.filename for file in _sent(builder)] == ["notes.md"]


def test_a_markdown_file_that_cannot_be_found_is_refused_naming_it(tmp_path: Path) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape("missing.md")):
        _ = _MarkdownBuilder(tmp_path).files("missing.md")


def test_a_markdown_url_is_refused_pointing_at_downloads(tmp_path: Path) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"download_from\(\)"):
        _ = _MarkdownBuilder(tmp_path).files("https://files.example.com/notes.md")


def test_files_hand_back_the_builder(tmp_path: Path) -> None:
    builder = _markdown(tmp_path, "notes.md")

    assert builder.files("notes.md") is builder


def test_markdown_files_given_are_what_the_route_needs(tmp_path: Path) -> None:
    _markdown(tmp_path, "notes.md").files("notes.md")._require_markdown()


def test_no_markdown_file_at_all_is_refused_naming_the_setter(tmp_path: Path) -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"files\(\)"):
        _MarkdownBuilder(tmp_path)._require_markdown()


@pytest.mark.parametrize("give", _STAND_INS.values(), ids=list(_STAND_INS))
def test_markdown_gotenberg_downloads_or_unpacks_stands_in_for_files_given(
    tmp_path: Path, give: Callable[[_MarkdownBuilder], _MarkdownBuilder]
) -> None:
    give(_MarkdownBuilder(tmp_path))._require_markdown()

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile
from xtr_jinja import EnvironmentOptions, FilesystemLoader, TemplateRenderer, create_environment

from tests.support.recording_client import RecordingClient
from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

if TYPE_CHECKING:
    from collections.abc import Callable

_TEMPLATES: Final = Path(__file__).resolve().parents[4] / "fixtures" / "templates"

_SETTERS: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "content": lambda builder: builder.content("page.html.j2"),
    "content_raw": lambda builder: builder.content_raw("<p>page</p>"),
    "content_file": lambda builder: builder.content_file(_TEMPLATES / "chromium_page.html"),
}

_CLEARS: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "content": lambda builder: builder.content(""),
    "content_raw": lambda builder: builder.content_raw(""),
}
"""Each setter given nothing at all."""


def _index(builder: ChromiumBuilder) -> MultipartFile | None:
    files = builder.build_payload().body.get("files", ())
    assert isinstance(files, tuple)
    return next((file for file in files if file.filename == "index.html"), None)


def test_content_raw_sends_the_html_as_the_page() -> None:
    builder = chromium_builder().content_raw("<p>Zoë</p>")

    assert _index(builder) == MultipartFile("<p>Zoë</p>".encode(), "index.html")


def test_content_file_sends_the_file_as_the_page_whatever_its_name() -> None:
    page = _TEMPLATES / "chromium_page.html"

    builder = chromium_builder().content_file(page)

    assert _index(builder) == MultipartFile(page, "index.html")


def test_content_file_finds_a_relative_path_in_the_asset_directories() -> None:
    builder = chromium_builder(assets_directory=_TEMPLATES).content_file("chromium_page.html")

    assert _index(builder) == MultipartFile(_TEMPLATES / "chromium_page.html", "index.html")


def test_content_file_refuses_a_file_it_cannot_find(tmp_path: Path) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"'page\.html'"):
        _ = chromium_builder(assets_directory=tmp_path).content_file("page.html")


def test_content_file_refuses_a_missing_page_calling_it_a_file(tmp_path: Path) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"No file is at .*page\.html"):
        _ = chromium_builder().content_file(tmp_path / "page.html")


def test_content_file_refuses_a_url_pointing_at_what_loads_one() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"URL.*download_from\(\)"):
        _ = chromium_builder().content_file("https://example.com/page.html")


@pytest.mark.anyio
async def test_content_given_as_raw_html_takes_the_place_of_a_template() -> None:
    builder = chromium_builder().content("broken.html.j2").content_raw("<p>page</p>")

    await builder._prepare()

    assert _index(builder) == MultipartFile(b"<p>page</p>", "index.html")


def test_content_given_as_a_template_takes_the_place_of_raw_html() -> None:
    builder = chromium_builder().content_raw("<p>page</p>").content("page.html.j2")

    assert _index(builder) is None


@pytest.mark.parametrize("setter", ["content", "content_raw"])
def test_empty_content_sends_no_page(setter: str) -> None:
    builder = _CLEARS[setter](chromium_builder().content_raw("<p>page</p>"))

    assert builder.build_payload().body == {}


def test_a_request_without_a_page_is_refused() -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        chromium_builder().header_raw("<p>head</p>")._validate()


@pytest.mark.parametrize("setter", list(_SETTERS))
def test_a_request_with_a_page_is_let_through(setter: str) -> None:
    builder = _SETTERS[setter](chromium_builder())

    builder._validate()


@pytest.mark.parametrize("setter", list(_SETTERS))
def test_each_content_setter_hands_back_the_builder(setter: str) -> None:
    builder = chromium_builder()

    assert _SETTERS[setter](builder) is builder


def test_the_page_is_no_option_an_application_configures() -> None:
    assert set(ChromiumBuilder.configuration_nodes()).isdisjoint(_SETTERS)


@pytest.mark.anyio
async def test_content_renders_a_template_file_through_an_xtr_jinja_environment() -> None:
    renderer = TemplateRenderer(
        create_environment(EnvironmentOptions(), FilesystemLoader([str(_TEMPLATES)]), [], {})
    )
    client = RecordingClient()
    builder = chromium_builder(template_renderer=renderer, client=client).content(
        "chromium_invoice.html.j2", {"number": "2026-042", "customer": "Zoë & Co"}
    )

    _ = await builder.generate()

    [(_, payload)] = client.calls
    [page] = payload.body["files"]
    assert isinstance(page, MultipartFile)
    assert (page.filename, page.content) == (
        "index.html",
        "<h1>Invoice 2026-042</h1>\n<p>Zoë &amp; Co</p>".encode(),
    )

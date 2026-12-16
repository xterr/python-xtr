from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder

if TYPE_CHECKING:
    from collections.abc import Callable

_PAGE: Final = Path(__file__).resolve().parents[4] / "fixtures" / "templates" / "chromium_page.html"

_SETTERS: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "header": lambda builder: builder.header("header.html.j2"),
    "header_raw": lambda builder: builder.header_raw("<p>head</p>"),
    "header_file": lambda builder: builder.header_file(_PAGE),
    "footer": lambda builder: builder.footer("footer.html.j2"),
    "footer_raw": lambda builder: builder.footer_raw("<p>foot</p>"),
    "footer_file": lambda builder: builder.footer_file(_PAGE),
}
"""Each setter, giving its part."""

_CLEARS: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "header": lambda builder: builder.header(""),
    "header_raw": lambda builder: builder.header_raw(""),
    "footer": lambda builder: builder.footer(""),
    "footer_raw": lambda builder: builder.footer_raw(""),
}
"""Each setter given nothing at all."""


def _parts(builder: ChromiumBuilder) -> tuple[MultipartFile, ...]:
    files = builder.build_payload().body.get("files", ())
    assert isinstance(files, tuple)
    return files


def test_header_raw_and_footer_raw_send_their_html_as_the_header_and_the_footer() -> None:
    builder = chromium_builder().header_raw("<p>head</p>").footer_raw("<p>foot</p>")

    assert _parts(builder) == (
        MultipartFile(b"<p>head</p>", "header.html"),
        MultipartFile(b"<p>foot</p>", "footer.html"),
    )


def test_header_file_and_footer_file_send_their_files_under_the_names_chromium_reads() -> None:
    builder = chromium_builder().header_file(_PAGE).footer_file(_PAGE)

    assert _parts(builder) == (
        MultipartFile(_PAGE, "header.html"),
        MultipartFile(_PAGE, "footer.html"),
    )


@pytest.mark.anyio
async def test_header_and_footer_templates_are_rendered_into_their_parts() -> None:
    builder = (
        chromium_builder()
        .header("header.html.j2", {"title": "Q3"})
        .footer("footer.html.j2", {"title": "Q3"})
    )

    await builder._prepare()

    assert _parts(builder) == (
        MultipartFile(b"<header>Q3</header>", "header.html"),
        MultipartFile(b"<footer>Q3</footer>", "footer.html"),
    )


@pytest.mark.parametrize("setter", list(_CLEARS))
def test_an_empty_part_sends_none_and_leaves_the_other_part(setter: str) -> None:
    builder = chromium_builder().header_raw("<p>head</p>").footer_raw("<p>foot</p>")

    left = [file.filename for file in _parts(_CLEARS[setter](builder))]

    assert left == (["footer.html"] if setter.startswith("header") else ["header.html"])


def test_the_header_and_the_footer_templates_are_options_an_application_configures() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert [(nodes[name].value_type, nodes[name].variadic) for name in ("header", "footer")] == [
        (str, False),
        (str, False),
    ]


@pytest.mark.parametrize("setter", list(_SETTERS))
def test_each_header_and_footer_setter_hands_back_the_builder(setter: str) -> None:
    builder = chromium_builder()

    assert _SETTERS[setter](builder) is builder

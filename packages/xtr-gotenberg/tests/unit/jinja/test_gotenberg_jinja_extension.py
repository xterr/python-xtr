"""A page a builder renders uploads the files it loads, and links each by its uploaded name."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Final

import jinja2
import pytest
from xtr_http_client_contracts import MultipartFile
from xtr_jinja import EnvironmentOptions, TemplateRenderer, create_environment

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.builder.pdf import HtmlPdfBuilder
from xtr_gotenberg.exception import (
    InvalidBuilderConfigurationError,
    LogicError,
    PartRenderingError,
)
from xtr_gotenberg.jinja import GotenbergJinjaExtension
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

_TEMPLATES: Final = {
    "asset.html.j2": '<img src="{{ gotenberg_asset(path) }}">',
    "font_face.html.j2": "<style>{{ gotenberg_font_face(path, name) }}</style>",
    "font_style_tag.html.j2": "{{ gotenberg_font_style_tag(path, name) }}",
}
_FUNCTIONS: Final = {
    "gotenberg_asset": "asset.html.j2",
    "gotenberg_font_face": "font_face.html.j2",
    "gotenberg_font_style_tag": "font_style_tag.html.j2",
}


def _renderer() -> TemplateRenderer:
    """A renderer of the templates above, through an environment built as xtr-jinja builds one."""
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader(_TEMPLATES), [GotenbergJinjaExtension()], {}
    )
    return TemplateRenderer(environment)


def _asset(assets: Path, path: str) -> Path:
    """Write an asset at ``path`` under ``assets``; return where."""
    asset = assets / path
    asset.parent.mkdir(parents=True, exist_ok=True)
    _ = asset.write_bytes(b"asset")
    return asset


async def _sent(
    assets: Path, template: str, context: Mapping[str, object]
) -> dict[str, MultipartFile]:
    """Make a PDF of ``template`` rendered with ``context``; return the files sent, by name."""
    client = RecordingClient()
    builder = HtmlPdfBuilder(
        client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({}),
        AssetBaseDirFormatter(assets, [assets]),
        _renderer(),
    )

    _ = await builder.content(template, context).generate()

    [(_, payload)] = client.calls
    files = payload.body["files"]
    assert isinstance(files, tuple)
    return {file.filename: file for file in files}


def _page(sent: Mapping[str, MultipartFile]) -> str:
    content = sent["index.html"].content
    assert isinstance(content, bytes)
    return content.decode()


def test_it_adds_the_asset_and_font_functions() -> None:
    assert set(GotenbergJinjaExtension().get_functions()) == set(_FUNCTIONS)


async def test_an_asset_is_uploaded_beside_the_page_which_links_it_by_its_name(
    tmp_path: Path,
) -> None:
    logo = _asset(tmp_path, "img/logo.png")

    sent = await _sent(tmp_path, "asset.html.j2", {"path": "img/logo.png"})

    assert (_page(sent), sent["logo.png"]) == (
        '<img src="logo.png">',
        MultipartFile(logo, "logo.png"),
    )


async def test_the_name_given_is_the_one_gotenberg_keys_the_upload_by(tmp_path: Path) -> None:
    # Decomposed, as some file systems hand names out; Gotenberg keys the upload composed.
    _ = _asset(tmp_path, "Zoe\u0308.png")

    sent = await _sent(tmp_path, "asset.html.j2", {"path": "Zoe\u0308.png"})

    assert (_page(sent), "Zo\u00eb.png" in sent) == ('<img src="Zo\u00eb.png">', True)


async def test_the_name_given_is_escaped_as_any_text_of_the_page(tmp_path: Path) -> None:
    _ = _asset(tmp_path, "a&b.png")

    sent = await _sent(tmp_path, "asset.html.j2", {"path": "a&b.png"})

    assert _page(sent) == '<img src="a&amp;b.png">'


async def test_a_font_face_rule_names_the_uploaded_font(tmp_path: Path) -> None:
    font = _asset(tmp_path, "fonts/inter.woff2")

    sent = await _sent(
        tmp_path, "font_face.html.j2", {"path": "fonts/inter.woff2", "name": "Inter Display"}
    )

    assert (_page(sent), sent["inter.woff2"]) == (
        '<style>@font-face { font-family: "Inter Display"; src: url("inter.woff2"); }</style>',
        MultipartFile(font, "inter.woff2"),
    )


async def test_the_font_style_tag_is_written_as_markup(tmp_path: Path) -> None:
    _ = _asset(tmp_path, "fonts/inter.woff2")

    sent = await _sent(
        tmp_path, "font_style_tag.html.j2", {"path": "fonts/inter.woff2", "name": "Inter"}
    )

    assert _page(sent) == (
        '<style>@font-face { font-family: "Inter"; src: url("inter.woff2"); }</style>'
    )


async def test_a_font_name_ends_neither_its_string_nor_the_style_element(tmp_path: Path) -> None:
    _ = _asset(tmp_path, "inter.woff2")
    name = 'x"; } </style><script>alert(1)</script>'

    sent = await _sent(tmp_path, "font_style_tag.html.j2", {"path": "inter.woff2", "name": name})

    assert _page(sent) == (
        '<style>@font-face { font-family: "x\\22 \\3b  \\7d  \\3c \\2f style\\3e \\3c script\\3e '
        'alert\\28 1\\29 \\3c \\2f script\\3e "; src: url("inter.woff2"); }</style>'
    )


async def test_a_font_file_name_ends_neither_its_url_nor_the_rule(tmp_path: Path) -> None:
    _ = _asset(tmp_path, 'a"b(1).woff2')

    sent = await _sent(tmp_path, "font_face.html.j2", {"path": 'a"b(1).woff2', "name": "A"})

    assert _page(sent) == (
        '<style>@font-face { font-family: "A"; src: url("a\\22 b\\28 1\\29 .woff2"); }</style>'
    )


@pytest.mark.parametrize("function", sorted(_FUNCTIONS))
async def test_a_function_used_outside_a_builder_s_page_is_refused_naming_it(
    function: str,
) -> None:
    with pytest.raises(LogicError, match=rf"^{function}\(\) .*builder"):
        _ = await _renderer().render(_FUNCTIONS[function], {"path": "logo.png", "name": "A"})


async def test_an_asset_that_cannot_be_found_fails_the_page(tmp_path: Path) -> None:
    with pytest.raises(PartRenderingError, match=r"'index\.html'") as failed:
        _ = await _sent(tmp_path, "asset.html.j2", {"path": "missing.png"})

    assert isinstance(failed.value.__cause__, InvalidBuilderConfigurationError)


async def test_an_asset_is_looked_for_off_the_event_loop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = _asset(tmp_path, "logo.png")
    looked_for_on: list[int] = []
    resolve = AssetBaseDirFormatter.resolve

    def recording_resolve(formatter: AssetBaseDirFormatter, path: str | os.PathLike[str]) -> str:
        looked_for_on.append(threading.get_ident())
        return resolve(formatter, path)

    monkeypatch.setattr(AssetBaseDirFormatter, "resolve", recording_resolve)

    _ = await _sent(tmp_path, "asset.html.j2", {"path": "logo.png"})

    [thread] = looked_for_on
    assert thread != threading.get_ident()

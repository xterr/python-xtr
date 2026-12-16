from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.recording_client import RecordingClient
from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.builder.behavior.chromium import BUILDER_CONTEXT_KEY
from xtr_gotenberg.exception import (
    GotenbergRuntimeError,
    InvalidBuilderConfigurationError,
    LogicError,
    PartRenderingError,
)
from xtr_gotenberg.stage import InsertStage

if TYPE_CHECKING:
    from pathlib import Path


def _files(builder: ChromiumBuilder) -> dict[str, bytes | str]:
    """Each file sent under ``files``, by name: its bytes, or the path it is read from."""
    files = builder.build_payload().body.get("files", ())
    assert isinstance(files, tuple)
    return {
        file.filename: file.content if isinstance(file.content, bytes) else str(file.content)
        for file in files
    }


def test_the_page_its_header_its_footer_and_its_assets_are_all_sent_under_files(
    tmp_path: Path,
) -> None:
    logo = tmp_path / "logo.png"
    _ = logo.write_bytes(b"\x89PNG")
    builder = chromium_builder(assets_directory=tmp_path)

    _ = builder.content_raw("<p>page</p>").header_raw("<p>head</p>").footer_raw("<p>foot</p>")

    assert _files(builder.add_asset("logo.png")) == {
        "index.html": b"<p>page</p>",
        "header.html": b"<p>head</p>",
        "footer.html": b"<p>foot</p>",
        "logo.png": str(logo),
    }


def test_the_files_a_stage_reads_are_sent_beside_the_parts() -> None:
    cover = MultipartFile(b"%PDF-cover", "cover.pdf")

    builder = chromium_builder().content_raw("<p>page</p>").stages(InsertStage(cover))

    assert list(_files(builder)) == ["index.html", "cover.pdf"]


def test_two_parts_of_one_name_are_refused_when_the_request_is_written(tmp_path: Path) -> None:
    _ = (tmp_path / "index.html").write_bytes(b"<p>asset</p>")
    builder = chromium_builder(assets_directory=tmp_path).content_raw("<p>page</p>")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'index\.html'"):
        _ = builder.add_asset("index.html").build_payload()


def test_a_template_is_not_sent_before_it_is_rendered() -> None:
    builder = chromium_builder().content("page.html.j2", {"title": "Invoice"})

    assert _files(builder) == {}


@pytest.mark.anyio
async def test_preparing_renders_each_template_into_its_part() -> None:
    builder = chromium_builder().content("page.html.j2", {"title": "Invoice"})

    await builder._prepare()

    assert _files(builder) == {"index.html": b"<h1>Invoice</h1>"}


@pytest.mark.anyio
async def test_a_template_is_rendered_with_the_builder_under_the_reserved_name() -> None:
    seen: list[object] = []
    builder = chromium_builder().content("builder.html.j2", {"record": seen.append})

    await builder._prepare()

    assert seen == [builder]


def test_the_reserved_name_is_the_one_the_template_helpers_read() -> None:
    assert BUILDER_CONTEXT_KEY == "_gotenberg_builder"


@pytest.mark.anyio
async def test_a_template_may_add_an_asset_as_it_renders(tmp_path: Path) -> None:
    logo = tmp_path / "logo.png"
    _ = logo.write_bytes(b"\x89PNG")
    builder = chromium_builder(assets_directory=tmp_path).content(
        "asset.html.j2", {"asset": "logo.png"}
    )

    await builder._prepare()

    assert _files(builder) == {"index.html": b'<img src="logo.png">', "logo.png": str(logo)}


@pytest.mark.anyio
async def test_a_part_rendered_once_is_not_rendered_again() -> None:
    seen: list[object] = []
    builder = chromium_builder().content("builder.html.j2", {"record": seen.append})
    await builder._prepare()

    await builder._prepare()

    assert len(seen) == 1


@pytest.mark.anyio
async def test_the_context_is_read_as_it_was_given() -> None:
    context = {"title": "Invoice"}
    builder = chromium_builder().content("page.html.j2", context)
    context["title"] = "Changed"

    await builder._prepare()

    assert _files(builder) == {"index.html": b"<h1>Invoice</h1>"}


@pytest.mark.anyio
async def test_a_template_failing_to_render_is_reported_naming_it_and_its_part() -> None:
    builder = chromium_builder().header("broken.html.j2")

    with pytest.raises(PartRenderingError, match=r"'broken\.html\.j2'.*'header\.html'") as caught:
        await builder._prepare()

    assert isinstance(caught.value.__cause__, ZeroDivisionError)


@pytest.mark.anyio
async def test_a_missing_template_is_reported_as_a_part_that_cannot_be_rendered() -> None:
    builder = chromium_builder().content("missing.html.j2")

    with pytest.raises(PartRenderingError, match=r"'missing\.html\.j2'") as caught:
        await builder._prepare()

    assert isinstance(caught.value.__cause__, jinja2.TemplateNotFound)


@pytest.mark.anyio
async def test_a_missing_template_is_named_without_the_template_engine_s_own_terms() -> None:
    builder = chromium_builder().content("missing.html.j2")

    with pytest.raises(PartRenderingError, match=r"no template 'missing\.html\.j2'") as caught:
        await builder._prepare()

    assert "namespace" not in str(caught.value)


def test_a_template_with_no_renderer_is_refused_naming_what_renders_it() -> None:
    builder = chromium_builder(template_renderer=None)

    with pytest.raises(GotenbergRuntimeError, match="xtr-jinja"):
        _ = builder.content("page.html.j2")


def test_a_context_using_the_reserved_name_is_refused_naming_it() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=BUILDER_CONTEXT_KEY):
        _ = chromium_builder().content("page.html.j2", {BUILDER_CONTEXT_KEY: "mine"})


def test_files_another_behaviour_put_under_files_are_refused() -> None:
    builder = chromium_builder()
    builder.get_body_bag().set("files", (MultipartFile(b"%PDF", "a.pdf"),))

    with pytest.raises(LogicError, match="files"):
        _ = builder.content_raw("<p>page</p>")


@pytest.mark.anyio
async def test_a_document_asked_for_is_sent_with_its_templates_rendered() -> None:
    client = RecordingClient()
    builder = chromium_builder(client=client).content("page.html.j2", {"title": "Invoice"})

    _ = await builder.generate()

    [(_, payload)] = client.calls
    assert payload.body["files"] == (MultipartFile(b"<h1>Invoice</h1>", "index.html"),)

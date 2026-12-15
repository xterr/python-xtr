from __future__ import annotations

import json
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.set_bookmarks_pdf_builder import SetBookmarksPdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import SetBookmarksStage
from xtr_gotenberg.value_object import Bookmark, DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})
_INTRO = Bookmark("Intro", 1, (Bookmark("Scope", 2),))
_ANNEX = Bookmark("Annex", 9)


def _builder(client: RecordingClient | None = None) -> SetBookmarksPdfBuilder:
    return SetBookmarksPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/set-bookmarks",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "bookmarks": lambda builder: builder.bookmarks(_INTRO),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_outline_is_sent_as_one_json_array_of_nested_bookmarks() -> None:
    builder = _builder().bookmarks(_INTRO, _ANNEX)

    assert json.loads(str(builder.build_payload().body["bookmarks"])) == [
        {
            "title": "Intro",
            "pageNumber": 1,
            "children": [{"title": "Scope", "pageNumber": 2, "children": []}],
        },
        {"title": "Annex", "pageNumber": 9, "children": []},
    ]


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_builder().bookmarks(_INTRO).build_payload().body)

    assert sent == set(table_route("/forms/pdf/set-bookmarks").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_writing_the_outline() -> None:
    builder = _builder().bookmarks(_INTRO, _ANNEX)

    assert builder._stage() == SetBookmarksStage((_INTRO, _ANNEX))


def test_bookmarks_given_again_take_the_place_of_the_outline() -> None:
    builder = _builder().bookmarks(_INTRO).bookmarks(_ANNEX)

    assert builder._stage() == SetBookmarksStage((_ANNEX,))


def test_the_outline_is_no_configuration_node() -> None:
    options = set(stage_option_fields(SetBookmarksStage))

    assert options & set(SetBookmarksPdfBuilder.configuration_nodes()) == set()


def test_no_bookmark_at_all_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).bookmarks(_INTRO).bookmarks()

    with pytest.raises(MissingRequiredFieldError, match=r"bookmarks\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_outline_to_the_set_bookmarks_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).bookmarks(_ANNEX).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/set-bookmarks",
        {"files": (_DOC,), "bookmarks": '[{"title":"Annex","pageNumber":9,"children":[]}]'},
    )

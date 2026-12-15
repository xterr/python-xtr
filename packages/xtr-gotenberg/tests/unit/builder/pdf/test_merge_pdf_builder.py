from __future__ import annotations

import json
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.merge_pdf_builder import MergePdfBuilder
from xtr_gotenberg.enumeration import FileBookmarkLabel
from xtr_gotenberg.value_object import DownloadFrom, FileBookmarks
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_A = MultipartFile(b"%PDF-a", "a.pdf")
_B = MultipartFile(b"%PDF-b", "b.pdf")


def _builder(client: RecordingClient | None = None) -> MergePdfBuilder:
    return MergePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/merge",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "file_bookmarks": (FileBookmarks(),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={"files": lambda builder: builder.files(_A, _B)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_bookmarks_it_adds_for_each_pdf_are_sent_as_a_json_object() -> None:
    bookmarks = FileBookmarks(label=(FileBookmarkLabel.FILENAME,), labels={"b.pdf": "Annex"})

    builder = _builder().files(_A, _B).file_bookmarks(bookmarks)

    assert json.loads(str(builder.build_payload().body["fileBookmarks"])) == {
        "label": ["filename"],
        "labels": {"b.pdf": "Annex"},
    }


def test_dropping_signatures_is_asked_for_by_default() -> None:
    assert _builder().drop_signatures().build_payload().body == {"dropSignatures": "true"}


def test_the_options_are_configuration_nodes() -> None:
    assert {"file_bookmarks", "drop_signatures"} <= set(MergePdfBuilder.configuration_nodes())


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_merge_to_the_merge_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_A, _B).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/merge", {"files": (_A, _B)})

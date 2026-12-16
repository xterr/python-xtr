from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BehaviorBuilder, behavior_builder

if TYPE_CHECKING:
    from pathlib import Path

_DOCS = MultipartFile(b"PK-docs", "docs.zip")
_SCANS = MultipartFile(b"PK-scans", "scans.zip")


def test_archives_are_sent_under_archives_in_the_order_given() -> None:
    payload = behavior_builder().archives(_SCANS, _DOCS).build_payload()

    assert payload.body == {"archives": (_SCANS, _DOCS)}


def test_archives_of_every_kind_are_sent_under_their_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "docs.zip"
    _ = path.write_bytes(b"PK")

    builder = behavior_builder().archives(path, ("tmp/scans.zip", b"PK"))

    assert builder.build_payload().body["archives"] == (
        MultipartFile(path, "docs.zip"),
        MultipartFile(b"PK", "scans.zip"),
    )


def test_an_archive_path_given_as_text_is_sent_as_the_archive_it_names(tmp_path: Path) -> None:
    path = tmp_path / "docs.zip"
    _ = path.write_bytes(b"PK")

    builder = behavior_builder().archives(str(path))

    assert builder.build_payload().body["archives"] == (MultipartFile(path, "docs.zip"),)


def test_archives_may_share_a_name_since_gotenberg_keys_their_entries() -> None:
    again = MultipartFile(b"PK-other", "docs.zip")

    payload = behavior_builder().archives(_DOCS, again).build_payload()

    assert payload.body["archives"] == (_DOCS, again)


def test_archives_given_again_take_the_place_of_those_given_before() -> None:
    payload = behavior_builder().archives(_DOCS).archives(_SCANS).build_payload()

    assert payload.body == {"archives": (_SCANS,)}


def test_no_archive_given_leaves_none_to_send() -> None:
    payload = behavior_builder().archives(_DOCS).archives().build_payload()

    assert payload.body == {}


def test_archives_are_no_option_an_application_may_configure() -> None:
    assert "archives" not in BehaviorBuilder.configuration_nodes()


def test_archives_hands_back_the_builder() -> None:
    builder = behavior_builder()

    assert builder.archives(_DOCS) is builder

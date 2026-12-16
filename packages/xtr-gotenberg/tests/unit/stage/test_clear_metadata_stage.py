from __future__ import annotations

from xtr_gotenberg.stage import ClearMetadataStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert ClearMetadataStage().to_json() == {"op": "clear-metadata"}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert ClearMetadataStage(drop_signatures=True).to_json() == {
        "op": "clear-metadata",
        "dropSignatures": True,
    }


def test_it_reads_no_file() -> None:
    assert ClearMetadataStage().files() == ()

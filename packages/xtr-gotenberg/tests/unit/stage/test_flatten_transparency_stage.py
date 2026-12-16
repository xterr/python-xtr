from __future__ import annotations

from xtr_gotenberg.stage import FlattenTransparencyStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert FlattenTransparencyStage().to_json() == {"op": "flatten-transparency"}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert FlattenTransparencyStage(drop_signatures=False).to_json() == {
        "op": "flatten-transparency",
        "dropSignatures": False,
    }


def test_it_reads_no_file() -> None:
    assert FlattenTransparencyStage().files() == ()

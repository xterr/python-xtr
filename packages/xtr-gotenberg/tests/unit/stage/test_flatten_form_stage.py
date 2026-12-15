from __future__ import annotations

from xtr_gotenberg.stage import FlattenFormStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert FlattenFormStage().to_json() == {"op": "flatten-form"}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert FlattenFormStage(drop_signatures=True).to_json() == {
        "op": "flatten-form",
        "dropSignatures": True,
    }


def test_it_reads_no_file() -> None:
    assert FlattenFormStage().files() == ()

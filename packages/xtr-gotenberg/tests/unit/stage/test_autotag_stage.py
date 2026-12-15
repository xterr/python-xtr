from __future__ import annotations

from xtr_gotenberg.stage import AutotagStage


def test_it_sends_only_its_operation() -> None:
    assert AutotagStage().to_json() == {"op": "autotag"}


def test_it_reads_no_file() -> None:
    assert AutotagStage().files() == ()

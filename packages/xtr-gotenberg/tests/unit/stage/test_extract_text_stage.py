from __future__ import annotations

from xtr_gotenberg.enumeration import ExtractTextFormat
from xtr_gotenberg.stage import ExtractTextStage


def test_left_to_its_defaults_it_sends_only_its_operation() -> None:
    assert ExtractTextStage().to_json() == {"op": "extract-text"}


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    stage = ExtractTextStage(
        pages="1-2",
        format=ExtractTextFormat.MARKDOWN,
        invisible=True,
        artifacts=False,
        annotations=True,
    )

    assert stage.to_json() == {
        "op": "extract-text",
        "pages": "1-2",
        "format": "markdown",
        "invisible": True,
        "artifacts": False,
        "annotations": True,
    }


def test_it_reads_no_file() -> None:
    assert ExtractTextStage().files() == ()

from __future__ import annotations

from xtr_gotenberg.stage import ExtractAttachmentsStage


def test_left_to_its_defaults_it_extracts_every_attachment() -> None:
    assert ExtractAttachmentsStage().to_json() == {"op": "extract-attachments"}


def test_the_name_of_one_attachment_is_sent() -> None:
    assert ExtractAttachmentsStage(name="invoice.xml").to_json() == {
        "op": "extract-attachments",
        "name": "invoice.xml",
    }


def test_it_reads_no_file() -> None:
    assert ExtractAttachmentsStage().files() == ()

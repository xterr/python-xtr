from __future__ import annotations

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import AttachmentRelationship
from xtr_gotenberg.stage import AttachStage

_DATA = MultipartFile(b"<xml/>", "data.xml")


def test_the_file_is_named_by_the_upload_it_reads() -> None:
    assert AttachStage(_DATA).to_json() == {"op": "attach", "file": "data.xml"}


def test_every_option_is_sent_under_its_name() -> None:
    stage = AttachStage(
        _DATA,
        name="invoice.xml",
        mime_type="application/xml",
        relationship=AttachmentRelationship.ALTERNATIVE,
    )

    assert stage.to_json() == {
        "op": "attach",
        "file": "data.xml",
        "name": "invoice.xml",
        "mimeType": "application/xml",
        "relationship": "Alternative",
    }


def test_it_reads_the_file() -> None:
    assert AttachStage(_DATA).files() == (_DATA,)

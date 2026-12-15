from __future__ import annotations

from xtr_gotenberg.testing import RecordedPart


def test_a_form_field_reads_as_its_name_and_its_text() -> None:
    assert str(RecordedPart("landscape", None, None, "true")) == "landscape = 'true'"


def test_a_file_reads_as_its_name_its_type_and_its_size_never_its_content() -> None:
    part = RecordedPart("files", "a.pdf", "application/pdf", b"%PDF-1.7")

    assert str(part) == "files = file 'a.pdf' (application/pdf, 8 bytes)"

from __future__ import annotations

from xtr_gotenberg.enumeration import NativePdfua


def test_the_conformance_is_sent_as_the_value_gotenberg_reads() -> None:
    assert f"{NativePdfua.PDF_UA_1}" == "PDF/UA-1"


def test_the_conformance_is_read_back_from_its_value() -> None:
    assert NativePdfua("PDF/UA-1") is NativePdfua.PDF_UA_1

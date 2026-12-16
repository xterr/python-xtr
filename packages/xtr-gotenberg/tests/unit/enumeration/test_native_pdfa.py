from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import NativePdfa


@pytest.mark.parametrize("conformance", list(NativePdfa))
def test_a_conformance_is_sent_as_the_value_gotenberg_reads(conformance: NativePdfa) -> None:
    assert f"{conformance}" == conformance.value


def test_a_conformance_is_read_back_from_its_value() -> None:
    assert NativePdfa("PDF/A-3b") is NativePdfa.PDF_A_3B

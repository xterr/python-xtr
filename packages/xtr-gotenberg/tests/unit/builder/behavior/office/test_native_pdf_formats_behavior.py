from __future__ import annotations

import pytest

from xtr_gotenberg.builder.behavior.office import NativePdfFormatsBehavior
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.enumeration import NativePdfa, NativePdfua
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_native_pdfa_is_sent_as_the_conformance_gotenberg_reads(
    builder: OfficePdfBuilder,
) -> None:
    body = builder.native_pdfa(NativePdfa.PDF_A_2B).build_payload().body

    assert body == {"nativePdfa": "PDF/A-2b"}


def test_native_pdfua_asks_for_pdf_ua_1_by_its_bare_call(builder: OfficePdfBuilder) -> None:
    assert builder.native_pdfua().build_payload().body == {"nativePdfua": "PDF/UA-1"}


def test_native_tagged_pdf_is_turned_on_by_its_bare_call(builder: OfficePdfBuilder) -> None:
    assert builder.native_tagged_pdf().build_payload().body == {"nativeTaggedPdf": "true"}


def test_native_tagged_pdf_is_turned_off_when_asked(builder: OfficePdfBuilder) -> None:
    body = builder.native_tagged_pdf(tagged=False).build_payload().body

    assert body == {"nativeTaggedPdf": "false"}


@pytest.mark.parametrize(
    "pdfa", [pdfa for pdfa in NativePdfa if pdfa is not NativePdfa.PDF_A_4], ids=str
)
def test_a_pdf_a_level_paired_with_pdf_ua_passes_the_check(
    builder: OfficePdfBuilder, pdfa: NativePdfa
) -> None:
    builder.native_pdfa(pdfa).native_pdfua()._check_native_pdf_formats()


@pytest.mark.parametrize("pdfa", list(NativePdfa), ids=str)
def test_a_pdf_a_level_alone_passes_the_check(builder: OfficePdfBuilder, pdfa: NativePdfa) -> None:
    builder.native_pdfa(pdfa)._check_native_pdf_formats()


def test_pdf_ua_alone_passes_the_check(builder: OfficePdfBuilder) -> None:
    builder.native_pdfua()._check_native_pdf_formats()


def test_pdf_a_4_with_pdf_ua_is_refused_pointing_to_the_remediate_stage(
    builder: OfficePdfBuilder,
) -> None:
    _ = builder.native_pdfa(NativePdfa.PDF_A_4).native_pdfua()

    with pytest.raises(InvalidBuilderConfigurationError, match="RemediateStage"):
        builder._check_native_pdf_formats()


def test_every_setter_hands_back_the_builder(builder: OfficePdfBuilder) -> None:
    returned = [
        builder.native_pdfa(NativePdfa.PDF_A_1B),
        builder.native_pdfua(),
        builder.native_tagged_pdf(),
    ]

    assert all(setter is builder for setter in returned)


def test_every_option_is_one_an_application_may_configure() -> None:
    nodes = OfficePdfBuilder.configuration_nodes()
    expected: dict[str, object] = {
        "native_pdfa": NativePdfa,
        "native_pdfua": NativePdfua,
        "native_tagged_pdf": bool,
    }

    assert {name: nodes[name].value_type for name in expected} == expected


def test_it_declares_no_other_option() -> None:
    declared = {name for name in vars(NativePdfFormatsBehavior) if not name.startswith("_")}

    assert declared == {"native_pdfa", "native_pdfua", "native_tagged_pdf"}

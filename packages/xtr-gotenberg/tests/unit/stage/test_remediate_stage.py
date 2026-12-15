from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import FacturXLevel, RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import RemediateStage

_XML = MultipartFile(b"<Invoice/>", "factur-x.xml")
_A = RemediationProfile


def test_one_profile_is_sent_as_a_string() -> None:
    assert RemediateStage(_A.PDF_A_2B).to_json() == {"op": "remediate", "profile": "PDF/A-2b"}


def test_a_pair_of_profiles_is_sent_as_a_json_array_in_the_order_given() -> None:
    assert RemediateStage((_A.PDF_UA_1, _A.PDF_A_3B)).to_json() == {
        "op": "remediate",
        "profile": ["PDF/UA-1", "PDF/A-3b"],
    }


@pytest.mark.parametrize(
    "pair",
    [
        (_A.PDF_A_1A, _A.PDF_UA_1),
        (_A.PDF_A_3U, _A.PDF_UA_1),
        (_A.FACTUR_X, _A.PDF_UA_1),
        (_A.PDF_A_4, _A.PDF_UA_2),
        (_A.PDF_UA_2, _A.PDF_A_4F),
    ],
)
def test_a_pdf_a_profile_pairs_with_the_pdf_ua_profile_of_its_pdf_version(
    pair: tuple[RemediationProfile, RemediationProfile],
) -> None:
    assert RemediateStage(pair).profile == pair


@pytest.mark.parametrize(
    "pair",
    [
        (_A.PDF_A_2B, _A.PDF_UA_2),
        (_A.PDF_A_4E, _A.PDF_UA_1),
        (_A.PDF_A_2B, _A.PDF_A_3B),
        (_A.PDF_UA_1, _A.PDF_UA_2),
        (_A.PDF_UA_1, _A.PDF_UA_1),
    ],
)
def test_any_other_pair_is_refused(pair: tuple[RemediationProfile, RemediationProfile]) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="pair"):
        _ = RemediateStage(pair)


def test_every_option_of_a_factur_x_invoice_is_sent_under_its_name() -> None:
    stage = RemediateStage(
        (_A.FACTUR_X, _A.PDF_UA_1),
        language="fr",
        aggressive=True,
        figure_alt_text="A figure",
        xml=_XML,
        level=FacturXLevel.BASIC_WL,
        document_type="CREDIT_NOTE",
        drop_signatures=True,
    )

    assert stage.to_json() == {
        "op": "remediate",
        "profile": ["Factur-X", "PDF/UA-1"],
        "language": "fr",
        "aggressive": True,
        "figureAltText": "A figure",
        "xml": "factur-x.xml",
        "level": "BASIC WL",
        "documentType": "CREDIT_NOTE",
        "dropSignatures": True,
    }


def test_it_reads_the_invoice_xml() -> None:
    stage = RemediateStage(_A.FACTUR_X, xml=_XML, level=FacturXLevel.MINIMUM)

    assert stage.files() == (_XML,)


def test_without_xml_it_reads_no_file() -> None:
    assert RemediateStage(_A.FACTUR_X).files() == ()


@pytest.mark.parametrize(
    ("xml", "level", "document_type"),
    [(_XML, None, None), (None, FacturXLevel.BASIC, None), (None, None, "INVOICE")],
)
def test_the_factur_x_options_are_refused_for_another_profile(
    xml: MultipartFile | None, level: FacturXLevel | None, document_type: str | None
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="Factur-X"):
        _ = RemediateStage(_A.PDF_A_3B, xml=xml, level=level, document_type=document_type)


@pytest.mark.parametrize(
    ("level", "document_type"), [(FacturXLevel.BASIC, None), (None, "INVOICE")]
)
def test_a_level_or_a_document_type_without_the_xml_is_refused(
    level: FacturXLevel | None, document_type: str | None
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="xml"):
        _ = RemediateStage(_A.FACTUR_X, level=level, document_type=document_type)


def test_the_xml_without_its_level_is_missing_the_level() -> None:
    with pytest.raises(MissingRequiredFieldError, match="level"):
        _ = RemediateStage(_A.FACTUR_X, xml=_XML)

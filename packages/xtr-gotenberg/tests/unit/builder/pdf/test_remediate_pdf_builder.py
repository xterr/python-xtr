from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.remediate_pdf_builder import RemediatePdfBuilder
from xtr_gotenberg.enumeration import FacturXLevel, RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import RemediateStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_XML = MultipartFile(b"<rsm:CrossIndustryInvoice/>", "factur-x.xml")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> RemediatePdfBuilder:
    return RemediatePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> RemediatePdfBuilder:
    return (
        _builder()
        .profile(RemediationProfile.FACTUR_X, RemediationProfile.PDF_UA_1)
        .language("fr")
        .aggressive()
        .figure_alt_text("Figure")
        .xml(_XML)
        .level(FacturXLevel.EN_16931)
        .document_type("CREDIT_NOTE")
        .drop_signatures()
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/remediate",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "profile": lambda builder: builder.profile(RemediationProfile.PDF_A_2B),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_has_a_setter_named_after_each_option_of_its_stage() -> None:
    lacking = [
        option
        for option in stage_option_fields(RemediateStage)
        if not callable(getattr(RemediatePdfBuilder, option, None))
    ]

    assert lacking == []


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/remediate").fields) - {"archives", "downloadFrom"}


def test_the_options_are_sent_as_flat_form_fields_with_the_xml_uploaded_under_files() -> None:
    assert _every_option().build_payload().body == {
        "profile": '["Factur-X","PDF/UA-1"]',
        "language": "fr",
        "aggressive": "true",
        "figureAltText": "Figure",
        "xml": "factur-x.xml",
        "files": (_XML,),
        "level": "EN 16931",
        "documentType": "CREDIT_NOTE",
        "dropSignatures": "true",
    }


def test_it_runs_the_stage_its_options_describe() -> None:
    assert _every_option()._stage() == RemediateStage(
        (RemediationProfile.FACTUR_X, RemediationProfile.PDF_UA_1),
        language="fr",
        aggressive=True,
        figure_alt_text="Figure",
        xml=_XML,
        level=FacturXLevel.EN_16931,
        document_type="CREDIT_NOTE",
        drop_signatures=True,
    )


def test_one_profile_is_sent_as_its_name() -> None:
    builder = _builder().profile(RemediationProfile.PDF_A_2B)

    assert builder.build_payload().body == {"profile": "PDF/A-2b"}


@pytest.mark.anyio
async def test_a_pdfa_3b_and_pdfua_1_pair_is_sent_as_the_profile_pair() -> None:
    client = RecordingClient()
    builder = _builder(client).files(_DOC)

    _ = await builder.profile(RemediationProfile.PDF_A_3B, RemediationProfile.PDF_UA_1).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/remediate",
        {"files": (_DOC,), "profile": '["PDF/A-3b","PDF/UA-1"]'},
    )


def test_no_profile_at_all_leaves_the_field_out() -> None:
    builder = _builder().profile(RemediationProfile.PDF_A_2B).profile()

    assert builder.build_payload().body == {}


def test_more_than_a_pair_of_profiles_is_refused_naming_them() -> None:
    builder = _builder()

    with pytest.raises(InvalidBuilderConfigurationError, match="PDF/A-2b, PDF/UA-1, PDF/A-4"):
        _ = builder.profile(
            RemediationProfile.PDF_A_2B, RemediationProfile.PDF_UA_1, RemediationProfile.PDF_A_4
        )


def test_a_pair_of_profiles_of_different_pdf_versions_is_refused() -> None:
    builder = (
        _builder().files(_DOC).profile(RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1)
    )

    with pytest.raises(InvalidBuilderConfigurationError, match="profile pair"):
        builder._validate()


def test_a_remediation_without_a_profile_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).language("fr")

    with pytest.raises(MissingRequiredFieldError, match=r"profile\(\)"):
        builder._validate()


def test_an_xml_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "factur-x.xml"
    _ = path.write_bytes(b"<invoice/>")

    builder = _builder().xml(path)

    assert builder.build_payload().body == {
        "xml": "factur-x.xml",
        "files": (MultipartFile(path, "factur-x.xml"),),
    }


def test_the_xml_keeps_its_name_when_the_pdfs_are_sorted_by_call() -> None:
    builder = _builder().files(_DOC).xml(_XML).sort_files_by_call()

    files = builder.build_payload().body["files"]

    assert isinstance(files, tuple)
    assert [file.filename for file in files] == ["000001-doc.pdf", "factur-x.xml"]


def test_how_to_remediate_is_configurable() -> None:
    nodes = set(RemediatePdfBuilder.configuration_nodes())

    assert {"profile", "language", "aggressive", "figure_alt_text", "drop_signatures"} <= nodes


def test_the_invoice_options_are_not_configurable_as_they_hold_for_factur_x_alone() -> None:
    nodes = set(RemediatePdfBuilder.configuration_nodes())

    assert nodes.isdisjoint({"xml", "level", "document_type"})

from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.validate_pdf_builder import ValidatePdfBuilder
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> ValidatePdfBuilder:
    return ValidatePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/validate",
    _builder,
    node_arguments={"download_from": (DownloadFrom("https://example.com/a.pdf"),)},
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "profile": lambda builder: builder.profile(RemediationProfile.PDF_A_2B),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    builder = (
        _builder()
        .files(_DOC)
        .archives(MultipartFile(b"PK", "pdfs.zip"))
        .download_from(DownloadFrom("https://example.com/a.pdf"))
        .password("secret")
        .profile(RemediationProfile.PDF_A_2B)
    )

    assert set(builder.build_payload().body) == set(table_route("/forms/pdf/validate").fields)


def test_one_profile_is_sent_as_its_name() -> None:
    builder = _builder().profile(RemediationProfile.PDF_UA_1)

    assert builder.build_payload().body == {"profile": "PDF/UA-1"}


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (RemediationProfile.PDF_A_3B, RemediationProfile.PDF_UA_1),
        (RemediationProfile.PDF_UA_2, RemediationProfile.PDF_A_4),
    ],
)
def test_a_profile_pair_is_sent_as_a_json_array_in_the_order_given(
    first: RemediationProfile, second: RemediationProfile
) -> None:
    builder = _builder().profile(first, second)

    assert builder.build_payload().body == {"profile": f'["{first}","{second}"]'}


def test_a_pair_of_profiles_of_different_pdf_versions_is_refused_naming_them() -> None:
    builder = _builder()

    with pytest.raises(InvalidBuilderConfigurationError, match="PDF/A-4, PDF/UA-1"):
        _ = builder.profile(RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1)


def test_more_than_a_pair_of_profiles_is_refused_naming_them() -> None:
    builder = _builder()

    with pytest.raises(InvalidBuilderConfigurationError, match="PDF/A-2b, PDF/UA-1, PDF/A-4"):
        _ = builder.profile(
            RemediationProfile.PDF_A_2B, RemediationProfile.PDF_UA_1, RemediationProfile.PDF_A_4
        )


def test_a_refused_profile_keeps_the_one_given_before() -> None:
    builder = _builder().profile(RemediationProfile.PDF_A_2B)

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.profile(RemediationProfile.PDF_A_4, RemediationProfile.PDF_UA_1)

    assert builder.build_payload().body == {"profile": "PDF/A-2b"}


def test_no_profile_at_all_leaves_the_field_out() -> None:
    builder = _builder().profile(RemediationProfile.PDF_A_2B).profile()

    assert builder.build_payload().body == {}


@pytest.mark.anyio
async def test_a_validation_without_a_profile_is_refused_naming_the_setter() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"profile\(\)"):
        _ = await _builder(client).files(_DOC).generate()

    assert client.calls == []


def test_the_profile_is_configurable() -> None:
    assert "profile" in ValidatePdfBuilder.configuration_nodes()


@pytest.mark.anyio
async def test_the_verdict_on_each_pdf_is_handed_back_by_the_name_of_the_pdf() -> None:
    client = RecordingClient()
    client.response = streamed(
        b'{"doc.pdf":{"profile":["PDF/A-2b","PDF/UA-1"],"compliant":false,'
        b'"violations":[{"clause":"6.2.11.4.1","testNumber":1,'
        b'"description":"font not embedded","context":"root","severity":"error"}]}}',
        {"Content-Type": "application/json"},
    )
    builder = _builder(client).files(_DOC)

    result = await builder.profile(
        RemediationProfile.PDF_A_2B, RemediationProfile.PDF_UA_1
    ).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/validate",
        {"files": (_DOC,), "profile": '["PDF/A-2b","PDF/UA-1"]'},
    )
    assert (await result.json())["doc.pdf"] == {
        "profile": ["PDF/A-2b", "PDF/UA-1"],
        "compliant": False,
        "violations": [
            {
                "clause": "6.2.11.4.1",
                "testNumber": 1,
                "description": "font not embedded",
                "context": "root",
                "severity": "error",
            }
        ],
    }

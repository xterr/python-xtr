from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

import pytest
from xtr_http_client import MockHttpClient, MockResponse, TraceableHttpClient
from xtr_http_client_contracts import MultipartFile
from xtr_logging_contracts import AbstractLogger

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.sign_pdf_builder import SignPdfBuilder
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import SignStage
from xtr_gotenberg.value_object import DownloadFrom, Version
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_logging_contracts import Context, LevelLike

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_PLANTED: Final = "planted-certificate-password"
_PRIVATE_KEY: Final = "planted-private-key"
_CERTIFICATE = MultipartFile(b"-----BEGIN CERTIFICATE-----", "signer.pem")
_KEY = MultipartFile(_PRIVATE_KEY.encode(), "signer.key")
_PKCS12 = MultipartFile(b"planted-pkcs12", "signer.p12")
_TSA: Final = "https://tsa.example.com/rfc3161"


def _builder(client: RecordingClient | None = None) -> SignPdfBuilder:
    return SignPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> SignPdfBuilder:
    return (
        _builder()
        .certificate(_CERTIFICATE)
        .key(_KEY)
        .certificate_password(_PLANTED)
        .reason("Approved")
        .location("Bucharest")
        .contact_info("legal@example.com")
        .name("Ada Lovelace")
        .pades()
        .timestamp_url(_TSA)
    )


@final
class _KeepingLogger(AbstractLogger):
    """Keeps every line it is told, message and context, to look for what it must not hold."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.lines.append(f"{level} {message} {context!r}")


CONTRACT: Final = BuilderContract(
    "/forms/pdf/sign",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "certificate": lambda builder: builder.certificate(_PKCS12),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_has_a_setter_named_after_each_option_of_its_stage() -> None:
    lacking = [
        option
        for option in stage_option_fields(SignStage)
        if not callable(getattr(SignPdfBuilder, option, None))
    ]

    assert lacking == []


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/sign").fields) - {"archives", "downloadFrom"}


def test_the_options_are_sent_as_flat_form_fields_with_the_files_uploaded_under_files() -> None:
    assert _every_option().build_payload().body == {
        "certificate": "signer.pem",
        "files": (_CERTIFICATE, _KEY),
        "key": "signer.key",
        "certificatePassword": _PLANTED,
        "reason": "Approved",
        "location": "Bucharest",
        "contactInfo": "legal@example.com",
        "name": "Ada Lovelace",
        "pades": "true",
        "timestampUrl": _TSA,
    }


def test_it_runs_the_stage_its_options_describe() -> None:
    assert _every_option()._stage() == SignStage(
        _CERTIFICATE,
        key=_KEY,
        certificate_password=_PLANTED,
        reason="Approved",
        location="Bucharest",
        contact_info="legal@example.com",
        name="Ada Lovelace",
        pades=True,
        timestamp_url=_TSA,
    )


def test_a_certificate_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "signer.p12"
    _ = path.write_bytes(b"p12")

    builder = _builder().certificate(path)

    assert builder.build_payload().body == {
        "certificate": "signer.p12",
        "files": (MultipartFile(path, "signer.p12"),),
    }


def test_the_certificate_keeps_its_name_when_the_pdfs_are_sorted_by_call() -> None:
    builder = _builder().files(_DOC).certificate(_PKCS12).sort_files_by_call()

    files = builder.build_payload().body["files"]

    assert isinstance(files, tuple)
    assert [file.filename for file in files] == ["000001-doc.pdf", "signer.p12"]


def test_a_signature_without_a_certificate_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).reason("Approved")

    with pytest.raises(MissingRequiredFieldError, match=r"certificate\(\)"):
        builder._validate()


def test_a_timestamp_authority_that_is_no_http_url_is_refused() -> None:
    builder = _builder().files(_DOC).certificate(_PKCS12).timestamp_url("tsa.example.com")

    with pytest.raises(InvalidBuilderConfigurationError, match="timestamp_url"):
        builder._validate()


def test_how_to_sign_is_configurable() -> None:
    nodes = set(SignPdfBuilder.configuration_nodes())

    assert {"reason", "location", "contact_info", "name", "pades", "timestamp_url"} <= nodes


def test_no_certificate_key_or_password_is_configurable_so_no_configuration_holds_one() -> None:
    nodes = set(SignPdfBuilder.configuration_nodes())

    assert nodes.isdisjoint({"certificate", "key", "certificate_password"})


def test_the_password_and_the_key_stay_out_of_the_repr_of_the_builder_and_its_body() -> None:
    builder = _every_option()

    shown = repr(builder) + repr(builder.get_body_bag())

    assert (_PLANTED in shown, _PRIVATE_KEY in shown) == (False, False)


def test_the_password_stays_out_of_the_repr_of_its_stage() -> None:
    assert _PLANTED not in repr(
        _builder().certificate(_PKCS12).certificate_password(_PLANTED)._stage()
    )


@pytest.mark.anyio
async def test_the_password_stays_out_of_a_refusal() -> None:
    with pytest.raises(MissingRequiredFieldError) as refused:
        _ = await _every_option().generate()

    assert _PLANTED not in str(refused.value)


@pytest.mark.anyio
async def test_the_password_and_the_key_reach_neither_a_log_nor_a_trace() -> None:
    logger = _KeepingLogger()
    http_client = TraceableHttpClient(
        MockHttpClient([MockResponse(b"%PDF")], base_uri="http://gotenberg:3000/")
    )
    builder = SignPdfBuilder(
        GotenbergClient(http_client),
        # A server older than the pinned release, so that something is logged.
        CheckedVersionFetcher(StaticVersionFetcher(Version.parse("9.0.0")), logger),
        WebhookConfigurationRegistry({}),
        logger,
    )

    _ = await (
        builder.files(_DOC)
        .certificate(_CERTIFICATE)
        .key(_KEY)
        .certificate_password(_PLANTED)
        .generate()
    )

    traces = http_client.get_traced_requests()
    recorded = repr(traces) + "\n".join(logger.lines)
    assert (len(traces), bool(logger.lines)) == (1, True)
    assert (_PLANTED in recorded, _PRIVATE_KEY in recorded) == (False, False)


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_certificate_to_the_sign_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).certificate(_PKCS12).pades().generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/sign",
        {"files": (_DOC, _PKCS12), "certificate": "signer.p12", "pades": "true"},
    )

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
from xtr_gotenberg.builder.pdf.encrypt_pdf_builder import EncryptPdfBuilder
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.enumeration import EncryptionAlgorithm
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import EncryptStage
from xtr_gotenberg.value_object import DownloadFrom, EncryptionPermissions, Version
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})
_USER: Final = "planted-user-password"
_OWNER: Final = "planted-owner-password"
_NO_PRINTING: Final = EncryptionPermissions(print=False, print_high_quality=False)


def _builder(client: RecordingClient | None = None) -> EncryptPdfBuilder:
    return EncryptPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> EncryptPdfBuilder:
    return (
        _builder()
        .user_password(_USER)
        .owner_password(_OWNER)
        .algorithm(EncryptionAlgorithm.AES_128)
        .permissions(_NO_PRINTING)
        .drop_signatures()
    )


def _shows_a_password(shown: str) -> bool:
    return _USER in shown or _OWNER in shown


@final
class _KeepingLogger(AbstractLogger):
    """Keeps every line it is told, message and context, to look for what it must not hold."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.lines.append(f"{level} {message} {context!r}")


CONTRACT: Final = BuilderContract(
    "/forms/pdf/encrypt",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
        "permissions": (_NO_PRINTING,),
    },
    # The route needs a password too, one of two the field table cannot mark required: the
    # request is only complete with one of them.
    required_field_setters={"files": lambda builder: builder.files(_DOC).user_password(_USER)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_has_a_setter_named_after_each_option_of_its_stage() -> None:
    lacking = [
        option
        for option in stage_option_fields(EncryptStage)
        if not callable(getattr(EncryptPdfBuilder, option, None))
    ]

    assert lacking == []


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/encrypt").fields) - _FILE_FIELDS


def test_the_options_are_sent_as_flat_form_fields() -> None:
    assert _every_option().build_payload().body == {
        "userPassword": _USER,
        "ownerPassword": _OWNER,
        "algorithm": "aes128",
        "permissions": (
            '{"print":false,"printHighQuality":false,"modifyContent":true,"extractText":true,'
            '"modifyAnnotations":true,"fillForms":true,"assemble":true}'
        ),
        "dropSignatures": "true",
    }


def test_it_runs_the_stage_its_options_describe() -> None:
    assert _every_option()._stage() == EncryptStage(
        user_password=_USER,
        owner_password=_OWNER,
        algorithm=EncryptionAlgorithm.AES_128,
        permissions=_NO_PRINTING,
        drop_signatures=True,
    )


def test_an_owner_password_alone_protects_the_pdf() -> None:
    builder = _builder().files(_DOC).owner_password(_OWNER)

    builder._validate()


@pytest.mark.anyio
async def test_an_encryption_without_a_password_is_refused_and_nothing_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match="needs a password"):
        _ = await _builder(client).files(_DOC).algorithm(EncryptionAlgorithm.AES_256).generate()

    assert client.calls == []


def test_how_to_encrypt_is_configurable() -> None:
    nodes = set(EncryptPdfBuilder.configuration_nodes())

    assert {"algorithm", "permissions", "drop_signatures"} <= nodes


def test_no_password_is_configurable_so_no_configuration_holds_one() -> None:
    nodes = set(EncryptPdfBuilder.configuration_nodes())

    assert nodes.isdisjoint({"user_password", "owner_password"})


def test_the_passwords_stay_out_of_the_repr_of_the_builder_its_body_and_its_stage() -> None:
    builder = _every_option()

    shown = repr(builder) + repr(builder.get_body_bag()) + repr(builder._stage())

    assert not _shows_a_password(shown)


@pytest.mark.anyio
async def test_the_passwords_stay_out_of_a_refusal() -> None:
    with pytest.raises(MissingRequiredFieldError) as refused:
        _ = await _every_option().generate()

    assert not _shows_a_password(str(refused.value))


@pytest.mark.anyio
async def test_the_passwords_reach_neither_a_log_nor_a_trace() -> None:
    logger = _KeepingLogger()
    http_client = TraceableHttpClient(
        MockHttpClient([MockResponse(b"%PDF")], base_uri="http://gotenberg:3000/")
    )
    builder = EncryptPdfBuilder(
        GotenbergClient(http_client),
        # A server older than the pinned release, so that something is logged.
        CheckedVersionFetcher(StaticVersionFetcher(Version.parse("9.0.0")), logger),
        WebhookConfigurationRegistry({}),
        logger,
    )

    _ = await builder.files(_DOC).user_password(_USER).owner_password(_OWNER).generate()

    traces = http_client.get_traced_requests()
    assert (len(traces), bool(logger.lines)) == (1, True)
    assert not _shows_a_password(repr(traces) + "\n".join(logger.lines))


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_the_encrypt_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).owner_password(_OWNER).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/encrypt",
        {"files": (_DOC,), "ownerPassword": _OWNER},
    )

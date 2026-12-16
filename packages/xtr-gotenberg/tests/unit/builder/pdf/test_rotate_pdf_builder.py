from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.rotate_pdf_builder import RotatePdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> RotatePdfBuilder:
    return RotatePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/rotate",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "angle": lambda builder: builder.angle(90),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_angle_and_the_pages_are_sent_as_given() -> None:
    builder = _builder().angle(-90).pages("1-2")

    assert builder.build_payload().body == {"angle": "-90", "pages": "1-2"}


def test_the_angle_is_a_configuration_node() -> None:
    assert "angle" in RotatePdfBuilder.configuration_nodes()


def test_it_takes_no_option_to_drop_signatures() -> None:
    assert not hasattr(RotatePdfBuilder, "drop_signatures")


def test_a_rotation_without_an_angle_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"angle\(\)"):
        builder._validate()


def test_an_angle_that_is_no_quarter_turn_is_refused() -> None:
    builder = _builder().files(_DOC).angle(45)

    with pytest.raises(InvalidBuilderConfigurationError, match="multiple of 90"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_nothing_for_an_angle_gotenberg_refuses() -> None:
    client = RecordingClient()

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = await _builder(client).files(_DOC).angle(45).generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_generate_async_sends_the_rotation_to_be_delivered_to_the_webhook() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)
    builder = _builder(client).files(_DOC).angle(90).webhook_configuration("billing")

    _ = await builder.generate_async()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.headers["Gotenberg-Webhook-Url"]) == (
        "forms/pdf/rotate",
        BILLING.success_url,
    )

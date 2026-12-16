from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.set_form_pdf_builder import SetFormPdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import SetFormStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/set-form"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")

# What the route reads besides the filling's options: the PDFs to fill.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> SetFormPdfBuilder:
    return SetFormPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> SetFormPdfBuilder:
    return _builder().fields({"form.name": "Ada", "form.agree": "Yes", "form.pets": ("cat", "dog")})


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "fields": lambda builder: builder.fields({"form.name": "Ada"}),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body)

    assert (
        sent
        == set(stage_option_fields(SetFormStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "fields": '{"form.name":"Ada","form.agree":"Yes","form.pets":["cat","dog"]}'
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == SetFormStage(
        {"form.name": "Ada", "form.agree": "Yes", "form.pets": ("cat", "dog")}
    )


def test_the_fields_are_sent_as_they_were_when_given() -> None:
    values: dict[str, str | tuple[str, ...]] = {"form.name": "Ada"}
    builder = _builder().fields(values)

    values["form.name"] = "Grace"

    assert builder.build_payload().body == {"fields": '{"form.name":"Ada"}'}


def test_fields_given_again_take_the_place_of_those_given_before() -> None:
    builder = _builder().fields({"form.name": "Ada"}).fields({"form.city": "London"})

    assert builder.build_payload().body == {"fields": '{"form.city":"London"}'}


def test_the_fields_are_no_configuration_node() -> None:
    assert "fields" not in SetFormPdfBuilder.configuration_nodes()


def test_a_form_filling_nothing_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).fields({})

    with pytest.raises(MissingRequiredFieldError, match=r"fields\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_fields_to_the_set_form_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).fields({"form.name": "Ada"}).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/set-form",
        {"files": (_DOC,), "fields": '{"form.name":"Ada"}'},
    )

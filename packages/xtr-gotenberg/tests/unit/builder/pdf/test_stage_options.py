from __future__ import annotations

import json
from typing import TYPE_CHECKING, ClassVar, Final, final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg import stage as stages
from xtr_gotenberg.builder._registry import registry_of
from xtr_gotenberg.builder.pdf._stage_options import StageOptionsBuilder, stage_option_fields
from xtr_gotenberg.builder.pdf.compose_pdf_builder import ComposePdfBuilder
from xtr_gotenberg.builder.pdf.delete_pdf_builder import DeletePdfBuilder
from xtr_gotenberg.builder.pdf.insert_pdf_builder import InsertPdfBuilder
from xtr_gotenberg.builder.pdf.merge_pdf_builder import MergePdfBuilder
from xtr_gotenberg.builder.pdf.rotate_pdf_builder import RotatePdfBuilder
from xtr_gotenberg.builder.pdf.select_pdf_builder import SelectPdfBuilder
from xtr_gotenberg.builder.pdf.split_pdf_builder import SplitPdfBuilder
from xtr_gotenberg.enumeration import (
    FileBookmarkLabel,
    PaperSize,
    RemediationProfile,
    StageOperation,
)
from xtr_gotenberg.exception import (
    InvalidBuilderConfigurationError,
    LogicError,
    MissingRequiredFieldError,
)
from xtr_gotenberg.stage import (
    AutotagStage,
    ComposeStage,
    DeleteStage,
    InsertStage,
    MergeStage,
    RemediateStage,
    RotateStage,
    SelectStage,
    SetFormStage,
    SplitStage,
)
from xtr_gotenberg.value_object import FileBookmarks, Placement
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_gotenberg.value_object import JsonValue

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_COVER = MultipartFile(b"%PDF-cover", "cover.pdf")

# What every route running one operation reads besides the operation's options.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


@final
class _Rotate(StageOptionsBuilder, stage=RotateStage):
    pass


@final
class _Split(StageOptionsBuilder, stage=SplitStage):
    pass


@final
class _Insert(StageOptionsBuilder, stage=InsertStage):
    pass


@final
class _Merge(StageOptionsBuilder, stage=MergeStage):
    pass


@final
class _Compose(StageOptionsBuilder, stage=ComposeStage):
    pass


@final
class _SetForm(StageOptionsBuilder, stage=SetFormStage):
    pass


@final
class _Remediate(StageOptionsBuilder, stage=RemediateStage):
    pass


@final
class _Autotag(StageOptionsBuilder, stage=AutotagStage):
    pass


def _make[BuilderT: StageOptionsBuilder](
    builder_class: type[BuilderT], client: RecordingClient | None = None
) -> BuilderT:
    return builder_class(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


_STAGES: Final[tuple[type[stages.StageInterface], ...]] = (
    stages.AttachStage,
    stages.AutotagStage,
    stages.ClearMetadataStage,
    stages.ComposeStage,
    stages.ConvertColorsStage,
    stages.DecryptStage,
    stages.DeleteStage,
    stages.DetachStage,
    stages.EncryptStage,
    stages.ExtractAttachmentsStage,
    stages.ExtractTextStage,
    stages.FlattenFormStage,
    stages.FlattenTransparencyStage,
    stages.InsertStage,
    stages.MergeStage,
    stages.OptimizeStage,
    stages.RedactStage,
    stages.RemediateStage,
    stages.RenderStage,
    stages.RotateStage,
    stages.SelectStage,
    stages.SetBookmarksStage,
    stages.SetFormStage,
    stages.SetMetadataStage,
    stages.SignStage,
    stages.SplitStage,
    stages.StampImageStage,
    stages.StampPdfStage,
    stages.StampTextStage,
    stages.TimestampStage,
)


def test_every_stage_is_checked_against_its_route() -> None:
    assert {stage.__name__ for stage in _STAGES} == set(stages.__all__) - {"StageInterface"}


@pytest.mark.parametrize("stage_class", _STAGES, ids=[stage.__name__ for stage in _STAGES])
def test_each_option_of_every_stage_maps_to_a_field_its_own_route_reads(
    stage_class: type[stages.StageInterface],
) -> None:
    route = table_route(f"/forms/pdf/{stage_class.operation}")

    fields = stage_option_fields(stage_class)

    assert set(fields.values()) == set(route.fields) - _FILE_FIELDS


def test_a_stage_class_that_is_no_dataclass_is_a_logic_error_naming_it() -> None:
    class _Plain:
        operation: ClassVar[StageOperation] = StageOperation.ROTATE

        def to_json(self) -> dict[str, JsonValue]:
            return {"op": "rotate"}

        def files(self) -> tuple[MultipartFile, ...]:
            return ()

    with pytest.raises(LogicError, match="_Plain is not a dataclass"):
        _ = stage_option_fields(_Plain)


def test_an_option_is_mapped_from_its_attribute_to_its_field() -> None:
    assert stage_option_fields(InsertStage) == {
        "source": "source",
        "at": "at",
        "source_pages": "sourcePages",
        "drop_signatures": "dropSignatures",
    }


def test_a_builder_sends_to_the_route_running_its_operation_alone() -> None:
    assert _make(_Rotate)._endpoint == "forms/pdf/rotate"


def test_a_builder_writes_each_option_of_its_stage_and_no_other() -> None:
    normalized = set(registry_of(_Rotate).payload_normalizers)

    assert normalized == {"angle", "pages"} | _FILE_FIELDS


def test_an_option_is_sent_under_the_field_gotenberg_reads() -> None:
    builder = _make(_Insert)._set_stage_option("source_pages", "1-2")

    assert builder.build_payload().body == {"sourcePages": "1-2"}


def test_a_boolean_option_is_sent_as_true_or_false() -> None:
    builder = _make(_Merge)._set_stage_option("drop_signatures", value=False)

    assert builder.build_payload().body == {"dropSignatures": "false"}


def test_an_option_set_again_takes_the_place_of_its_value() -> None:
    builder = _make(_Rotate)._set_stage_option("angle", 90)._set_stage_option("angle", 180)

    assert builder.build_payload().body == {"angle": "180"}


def test_an_option_set_to_none_is_left_out() -> None:
    builder = _make(_Rotate)._set_stage_option("pages", "1")._set_stage_option("pages", None)

    assert builder.build_payload().body == {}


def test_a_list_option_is_sent_as_json_text() -> None:
    builder = _make(_Split)._set_stage_option("ranges", ("1", "2-3"))

    assert builder.build_payload().body == {"ranges": '["1","2-3"]'}


def test_a_value_object_is_sent_as_the_json_it_turns_into() -> None:
    bookmarks = FileBookmarks(label=(FileBookmarkLabel.FILENAME,), labels={"a.pdf": "Annex"})

    builder = _make(_Merge)._set_stage_option("file_bookmarks", bookmarks)

    assert json.loads(str(builder.build_payload().body["fileBookmarks"])) == bookmarks.to_json()


def test_value_objects_in_a_list_are_sent_as_a_json_array_of_what_they_turn_into() -> None:
    placements = (Placement(page=1), Placement(page=1, x=300.0))

    builder = _make(_Compose)._set_stage_option("placements", placements)

    assert json.loads(str(builder.build_payload().body["placements"])) == [
        placement.to_json() for placement in placements
    ]


def test_an_enumeration_member_is_sent_as_its_value() -> None:
    builder = _make(_Compose)._set_stage_option("paper_size", PaperSize.A4)

    assert builder.build_payload().body == {"paperSize": "A4"}


def test_a_pair_of_enumeration_members_is_sent_as_a_json_array_of_their_values() -> None:
    pair = (RemediationProfile.PDF_A_2B, RemediationProfile.PDF_UA_1)

    builder = _make(_Remediate)._set_stage_option("profile", pair)

    assert builder.build_payload().body == {"profile": '["PDF/A-2b","PDF/UA-1"]'}


def test_a_mapping_option_is_sent_as_a_json_object() -> None:
    builder = _make(_SetForm)._set_stage_option("fields", {"name": "Ada", "pets": ("cat", "dog")})

    assert builder.build_payload().body == {"fields": '{"name":"Ada","pets":["cat","dog"]}'}


def test_a_file_option_names_the_upload_and_uploads_it_under_files() -> None:
    builder = _make(_Insert)._set_stage_option("source", _COVER)

    assert builder.build_payload().body == {"source": "cover.pdf", "files": (_COVER,)}


def test_a_file_option_is_uploaded_alongside_the_files_to_work_on() -> None:
    builder = _make(_Insert).files(_DOC)._set_stage_option("source", _COVER)

    assert builder.build_payload().body["files"] == (_DOC, _COVER)


def test_a_file_option_is_never_renamed_by_the_order_the_files_are_worked_on_in() -> None:
    builder = _make(_Insert).files(_DOC)._set_stage_option("source", _COVER).sort_files_by_call()

    files = builder.build_payload().body["files"]

    assert isinstance(files, tuple)
    assert [file.filename for file in files] == ["000001-doc.pdf", "cover.pdf"]


def test_a_file_option_given_as_a_file_to_work_on_too_is_refused_when_the_payload_is_built() -> (
    None
):
    builder = _make(_Insert).files(_COVER)._set_stage_option("source", _COVER)

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'cover\.pdf'"):
        _ = builder.build_payload()


def test_an_option_the_stage_does_not_hold_is_a_logic_error_naming_it() -> None:
    with pytest.raises(LogicError, match=r"'dpi'.*rotate"):
        _ = _make(_Rotate)._set_stage_option("dpi", 300)


def test_a_value_of_no_json_form_is_a_logic_error_naming_its_option() -> None:
    builder = _make(_Rotate)._set_stage_option("pages", b"1-2")

    with pytest.raises(LogicError, match=r"'pages'.*bytes"):
        _ = builder.build_payload()


def test_a_stage_without_options_sends_only_the_files() -> None:
    builder = _make(_Autotag).files(_DOC)

    assert builder.build_payload().body == {"files": (_DOC,)}
    assert set(registry_of(_Autotag).payload_normalizers) == _FILE_FIELDS


def test_the_stage_is_the_one_its_options_describe() -> None:
    builder = _make(_Rotate)._set_stage_option("angle", 90)._set_stage_option("pages", "1-2")

    assert builder._stage() == RotateStage(90, pages="1-2")


def test_a_request_without_a_file_to_work_on_is_refused() -> None:
    builder = _make(_Rotate)._set_stage_option("angle", 90)

    with pytest.raises(MissingRequiredFieldError, match="file"):
        builder._validate()


def test_a_request_without_an_option_its_stage_needs_is_refused_naming_its_setter() -> None:
    builder = _make(_Rotate).files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"angle\(\)"):
        builder._validate()


def test_a_request_the_stage_refuses_is_refused_with_the_stages_reason() -> None:
    builder = _make(_Rotate).files(_DOC)._set_stage_option("angle", 45)

    with pytest.raises(InvalidBuilderConfigurationError, match="multiple of 90"):
        builder._validate()


def test_a_request_meeting_its_stage_passes_validation() -> None:
    builder = _make(_Split).files(_DOC)._set_stage_option("every", 2)

    builder._validate()


def test_only_pdfs_are_taken_as_files_to_work_on() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"\.pdf.*'notes\.docx'"):
        _ = _make(_Rotate).files(("notes.docx", b"PK"))


@pytest.mark.anyio
async def test_a_configured_webhook_is_found_in_the_registry_the_builder_was_given() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)
    builder = (
        _make(_Rotate, client)
        .files(_DOC)
        ._set_stage_option("angle", 90)
        .webhook_configuration("billing")
    )

    _ = await builder.generate_async()

    [(_, payload)] = client.calls
    assert payload.headers["Gotenberg-Webhook-Url"] == BILLING.success_url


@pytest.mark.anyio
async def test_generate_sends_the_options_and_files_to_the_route() -> None:
    client = RecordingClient()
    builder = _make(_Insert, client).files(_DOC)._set_stage_option("source", _COVER)

    _ = await builder.generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/insert",
        {"files": (_DOC, _COVER), "source": "cover.pdf"},
    )


@pytest.mark.anyio
async def test_generate_sends_nothing_when_the_stage_refuses_the_options() -> None:
    client = RecordingClient()
    builder = _make(_Split, client).files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match="every or ranges"):
        _ = await builder.generate()

    assert client.calls == []


# Each page-operation builder with every option set, next to the stage holding the same.


def _merge() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    bookmarks = FileBookmarks(label=(FileBookmarkLabel.TITLE,), labels={"doc.pdf": "Doc"})
    return (
        _make(MergePdfBuilder).file_bookmarks(bookmarks).drop_signatures(),
        MergeStage(file_bookmarks=bookmarks, drop_signatures=True),
    )


def _split() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    return (
        _make(SplitPdfBuilder).every(2).ranges("1", "2-3").drop_signatures(drop=False),
        SplitStage(every=2, ranges=("1", "2-3"), drop_signatures=False),
    )


def _select() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    return (
        _make(SelectPdfBuilder).pages("3,1-2").drop_signatures(),
        SelectStage("3,1-2", drop_signatures=True),
    )


def _delete() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    return (
        _make(DeletePdfBuilder).pages("even").drop_signatures(),
        DeleteStage("even", drop_signatures=True),
    )


def _insert() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    return (
        _make(InsertPdfBuilder).source(_COVER).at(1).source_pages("1-2").drop_signatures(),
        InsertStage(_COVER, at=1, source_pages="1-2", drop_signatures=True),
    )


def _compose() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    placements = (Placement(page=1, scale=0.5), Placement(source_page=2, x=420.0, scale=0.5))
    return (
        _make(ComposePdfBuilder)
        .placements(*placements)
        .paper_size(PaperSize.A4)
        .paper_width("297mm")
        .paper_height("210mm")
        .drop_signatures(),
        ComposeStage(
            placements,
            paper_size=PaperSize.A4,
            paper_width="297mm",
            paper_height="210mm",
            drop_signatures=True,
        ),
    )


def _rotate() -> tuple[StageOptionsBuilder, stages.StageInterface]:
    return _make(RotatePdfBuilder).angle(-90).pages("1-2"), RotateStage(-90, pages="1-2")


type _Operation = Callable[[], tuple[StageOptionsBuilder, stages.StageInterface]]

_PAGE_OPERATIONS: Final[tuple[_Operation, ...]] = (
    _merge,
    _split,
    _select,
    _delete,
    _insert,
    _compose,
    _rotate,
)
_IDS: Final = [operation.__name__.removeprefix("_") for operation in _PAGE_OPERATIONS]


def _text(value: JsonValue) -> str:
    """Write ``value`` as a flat form field holds it."""
    match value:
        case bool():
            return "true" if value else "false"
        case list() | dict():
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        case _:
            return str(value)


@pytest.mark.parametrize("operation", _PAGE_OPERATIONS, ids=_IDS)
def test_a_page_operation_builder_has_a_setter_named_after_each_option_of_its_stage(
    operation: _Operation,
) -> None:
    builder, stage = operation()
    lacking: list[str] = []

    for option in stage_option_fields(type(stage)):
        setter: object = getattr(builder, option, None)
        if not callable(setter):
            lacking.append(option)

    assert lacking == []


@pytest.mark.parametrize("operation", _PAGE_OPERATIONS, ids=_IDS)
def test_a_page_operation_builder_with_every_option_set_sends_each_field_its_route_reads(
    operation: _Operation,
) -> None:
    builder, stage = operation()

    sent = set(builder.build_payload().body) - _FILE_FIELDS

    assert sent == set(table_route(f"/forms/pdf/{stage.operation}").fields) - _FILE_FIELDS


@pytest.mark.parametrize("operation", _PAGE_OPERATIONS, ids=_IDS)
def test_a_page_operation_builder_sends_its_stage_as_flat_form_fields(
    operation: _Operation,
) -> None:
    builder, stage = operation()

    body = dict(builder.build_payload().body)
    files = body.pop("files", ())

    assert (body, files) == (
        {name: _text(value) for name, value in stage.to_json().items() if name != "op"},
        stage.files(),
    )


@pytest.mark.parametrize("operation", _PAGE_OPERATIONS, ids=_IDS)
def test_a_page_operation_builder_runs_the_stage_its_options_describe(
    operation: _Operation,
) -> None:
    builder, stage = operation()

    assert builder._stage() == stage

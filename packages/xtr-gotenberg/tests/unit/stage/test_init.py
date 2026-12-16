"""Every operation the pinned field table lists has its stage, holding exactly its options."""

from __future__ import annotations

import inspect
import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.field_table import TABLE
from xtr_gotenberg import stage
from xtr_gotenberg.enumeration import (
    AttachmentRelationship,
    ColorTarget,
    EncryptionAlgorithm,
    ExtractTextFormat,
    FacturXLevel,
    PaperSize,
    RemediationProfile,
    RenderFormat,
    StageOperation,
    StampPosition,
    StandardFont,
)
from xtr_gotenberg.stage import (
    AttachStage,
    AutotagStage,
    ClearMetadataStage,
    ComposeStage,
    ConvertColorsStage,
    DecryptStage,
    DeleteStage,
    DetachStage,
    EncryptStage,
    ExtractAttachmentsStage,
    ExtractTextStage,
    FlattenFormStage,
    FlattenTransparencyStage,
    InsertStage,
    MergeStage,
    OptimizeStage,
    RedactStage,
    RemediateStage,
    RenderStage,
    RotateStage,
    SelectStage,
    SetBookmarksStage,
    SetFormStage,
    SetMetadataStage,
    SignStage,
    SplitStage,
    StageInterface,
    StampImageStage,
    StampPdfStage,
    StampTextStage,
    TimestampStage,
)
from xtr_gotenberg.value_object import (
    Bookmark,
    EncryptionPermissions,
    FileBookmarks,
    Placement,
    RedactionRegion,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_gotenberg.value_object import JsonValue


@dataclass(frozen=True, slots=True)
class _Option:
    type: str
    required: bool
    file: bool


def _table_options() -> dict[str, dict[str, _Option]]:
    table = cast("dict[str, object]", json.loads(TABLE.read_text(encoding="utf-8")))
    stages = cast("dict[str, dict[str, list[dict[str, object]]]]", table["stages"])
    return {
        operation: {
            cast("str", option["name"]): _Option(
                cast("str", option["type"]),
                cast("bool", option["required"]),
                cast("bool", option["file"]),
            )
            for option in facts["options"]
        }
        for operation, facts in stages.items()
    }


_TABLE: Final = _table_options()


def _upload(name: str) -> MultipartFile:
    return MultipartFile(b"\x00", name)


_PLANTED: Final = "planted-secret"
"""A password planted where nothing but Gotenberg may read it."""


_FULL: Final[Mapping[str, StageInterface]] = {
    "merge": MergeStage(file_bookmarks=FileBookmarks(), drop_signatures=True),
    # Both ways of splitting at once: Gotenberg refuses it, but every option is shown.
    "split": SplitStage(every=2, ranges=("1-2", "3"), drop_signatures=True),
    "select": SelectStage("1-2", drop_signatures=True),
    "delete": DeleteStage("odd", drop_signatures=True),
    "insert": InsertStage(_upload("cover.pdf"), at=1, source_pages="1", drop_signatures=True),
    "rotate": RotateStage(90, pages="1-2"),
    "stamp-text": StampTextStage(
        "DRAFT",
        pages="1",
        x=1.5,
        y=2.5,
        position=StampPosition.CENTER,
        font_size=20.5,
        font=StandardFont.COURIER,
        color="#ff0000",
        opacity=0.5,
        rotation=45.0,
    ),
    "stamp-image": StampImageStage(
        _upload("logo.png"),
        pages="1",
        x=1.5,
        y=2.5,
        position=StampPosition.TOP_RIGHT,
        width=100.0,
        height=50.0,
        opacity=0.5,
        rotation=45.0,
    ),
    "stamp-pdf": StampPdfStage(
        _upload("letterhead.pdf"),
        source_page=2,
        pages="1",
        x=1.5,
        y=2.5,
        position=StampPosition.BOTTOM,
        scale=0.5,
        opacity=0.5,
        rotation=45.0,
    ),
    "compose": ComposeStage(
        (Placement(),),
        paper_size=PaperSize.A4,
        paper_width="8.5in",
        paper_height="11in",
        drop_signatures=True,
    ),
    "set-metadata": SetMetadataStage(
        title="Report",
        author="Ada",
        subject="Sales",
        keywords="q3, sales",
        creator="xtr",
        producer="xtr",
        creation_date="D:20261001090000Z",
        mod_date="D:20261002090000+01'00'",
    ),
    "clear-metadata": ClearMetadataStage(drop_signatures=True),
    "set-bookmarks": SetBookmarksStage((Bookmark("Intro", 1),)),
    "set-form": SetFormStage({"name": "Ada", "languages": ("en", "fr")}),
    "flatten-form": FlattenFormStage(drop_signatures=True),
    "flatten-transparency": FlattenTransparencyStage(drop_signatures=True),
    "convert-colors": ConvertColorsStage(ColorTarget.CMYK, drop_signatures=True),
    "redact": RedactStage((RedactionRegion(1, 0, 0, 10, 10),), drop_signatures=True),
    "autotag": AutotagStage(),
    "attach": AttachStage(
        _upload("data.xml"),
        name="invoice.xml",
        mime_type="text/xml",
        relationship=AttachmentRelationship.DATA,
    ),
    "detach": DetachStage("invoice.xml"),
    "optimize": OptimizeStage(
        object_streams=False,
        dedup=False,
        recompress_images=False,
        compress_streams=False,
        subset_fonts=False,
        drop_signatures=True,
    ),
    "encrypt": EncryptStage(
        user_password=_PLANTED,
        owner_password=_PLANTED,
        algorithm=EncryptionAlgorithm.AES_128,
        permissions=EncryptionPermissions(print=False),
        drop_signatures=True,
    ),
    "decrypt": DecryptStage(password=_PLANTED, drop_signatures=True),
    "remediate": RemediateStage(
        RemediationProfile.FACTUR_X,
        language="fr",
        aggressive=True,
        figure_alt_text="Figure",
        xml=_upload("factur-x.xml"),
        level=FacturXLevel.EN_16931,
        document_type="INVOICE",
        drop_signatures=True,
    ),
    "sign": SignStage(
        _upload("cert.pem"),
        key=_upload("key.pem"),
        certificate_password=_PLANTED,
        reason="Approval",
        location="Paris",
        contact_info="ada@example.com",
        name="Ada",
        pades=True,
        timestamp_url="https://tsa.example.com",
    ),
    "timestamp": TimestampStage("https://tsa.example.com"),
    "render": RenderStage(pages="1", dpi=300, format=RenderFormat.JPEG, quality=80),
    "extract-attachments": ExtractAttachmentsStage(name="invoice.xml"),
    "extract-text": ExtractTextStage(
        pages="1",
        format=ExtractTextFormat.MARKDOWN,
        invisible=True,
        artifacts=True,
        annotations=True,
    ),
}
"""A stage of each operation with every option it has set."""


def _option_name(parameter: str) -> str:
    """Return the option a constructor parameter sets: its name, camel-cased."""
    return re.sub(r"_([a-z])", lambda letter: letter.group(1).upper(), parameter)


def _parameters(operation: str) -> Mapping[str, inspect.Parameter]:
    return inspect.signature(type(_FULL[operation])).parameters


def _is_of(value: JsonValue, json_type: str) -> bool:  # noqa: PLR0911 — one return per type
    """Tell whether ``value`` is of the JSON type the field table writes as ``json_type``."""
    match value:
        case bool():
            return json_type == "boolean"
        case int():
            return json_type in {"integer", "number"}
        case float():
            return json_type == "number"
        case str():
            return json_type in {"string", "string|array<string>"}
        case list():
            item_type = {
                "array<string>": "string",
                "array<object>": "object",
                "string|array<string>": "string",
            }.get(json_type)
            return item_type is not None and all(_is_of(item, item_type) for item in value)
        case dict():
            if json_type == "object<boolean>":
                return all(_is_of(item, "boolean") for item in value.values())
            return json_type == "object"
        case None:
            return False


def test_every_operation_the_table_lists_has_a_stage() -> None:
    assert sorted(_FULL) == sorted(_TABLE)


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_its_stage_runs_that_operation(operation: str) -> None:
    assert _FULL[operation].operation is StageOperation(operation)


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_its_stage_satisfies_the_stage_interface(operation: str) -> None:
    assert isinstance(_FULL[operation], StageInterface)


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_its_stage_takes_exactly_the_options_of_the_table(operation: str) -> None:
    assert sorted(map(_option_name, _parameters(operation))) == sorted(_TABLE[operation])


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_an_option_the_table_requires_is_positional_and_every_other_keyword_only(
    operation: str,
) -> None:
    positional = {
        _option_name(name)
        for name, parameter in _parameters(operation).items()
        if parameter.kind is not inspect.Parameter.KEYWORD_ONLY
    }

    assert positional == {name for name, option in _TABLE[operation].items() if option.required}


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_every_option_set_is_sent_under_its_name_and_nothing_else(operation: str) -> None:
    item = _FULL[operation].to_json()

    assert item.pop("op") == operation
    assert sorted(item) == sorted(_TABLE[operation])


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_every_option_is_sent_as_the_json_type_of_the_table(operation: str) -> None:
    item = _FULL[operation].to_json()

    assert {
        name: option.type
        for name, option in _TABLE[operation].items()
        if not _is_of(item[name], option.type)
    } == {}


@pytest.mark.parametrize("operation", sorted(_TABLE))
def test_the_files_it_reads_are_the_ones_its_file_options_name(operation: str) -> None:
    item = _FULL[operation].to_json()
    named = [item[name] for name, option in _TABLE[operation].items() if option.file]

    assert [upload.filename for upload in _FULL[operation].files()] == named


def test_every_exported_name_resolves() -> None:
    assert [name for name in stage.__all__ if not hasattr(stage, name)] == []


def test_it_exports_every_stage_and_the_stage_interface() -> None:
    assert sorted(stage.__all__) == sorted(
        {type(full).__name__ for full in _FULL.values()} | {"StageInterface"}
    )

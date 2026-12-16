from __future__ import annotations

import json
import re
import unicodedata
from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BehaviorBuilder, behavior_builder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import InsertStage, RotateStage, SplitStage, StampImageStage

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from xtr_gotenberg.stage import StageInterface

_LOGO = MultipartFile(b"\x89PNG", "logo.png")

_READING_A_FILE: Final[dict[str, Callable[[Path], StageInterface]]] = {
    "insert": lambda path: InsertStage(MultipartFile(path, "cover.pdf")),
    "stamp-image": lambda path: StampImageStage(MultipartFile(path, "logo.png")),
}
"""Stages reading a file of their own, by their operation, made to read it from a path."""


def test_stages_are_sent_as_one_json_array_of_native_values_in_the_order_given() -> None:
    builder = behavior_builder().stages(
        RotateStage(90, pages="1-2"), SplitStage(ranges=("1", "2-3"), drop_signatures=True)
    )

    assert json.loads(str(builder.build_payload().body["stages"])) == [
        {"op": "rotate", "angle": 90, "pages": "1-2"},
        {"op": "split", "ranges": ["1", "2-3"], "dropSignatures": True},
    ]


def test_the_files_a_stage_reads_are_uploaded_under_files() -> None:
    cover = MultipartFile(b"%PDF-cover", "cover.pdf")

    payload = behavior_builder().stages(InsertStage(cover), StampImageStage(_LOGO)).build_payload()

    assert payload.body["files"] == (cover, _LOGO)


def test_a_stage_names_the_upload_by_the_name_gotenberg_keys_it_by() -> None:
    decomposed = MultipartFile(b"%PDF", unicodedata.normalize("NFD", "résumé.pdf"))

    payload = behavior_builder().stages(InsertStage(decomposed)).build_payload()

    assert json.loads(str(payload.body["stages"]))[0]["source"] == unicodedata.normalize(
        "NFC", "résumé.pdf"
    )


def test_a_file_several_stages_read_is_uploaded_once() -> None:
    builder = behavior_builder().stages(
        StampImageStage(_LOGO, pages="1"), StampImageStage(_LOGO, pages="2")
    )

    assert builder.build_payload().body["files"] == (_LOGO,)


def test_two_stage_files_of_one_name_are_refused_when_the_payload_is_built() -> None:
    builder = behavior_builder().stages(
        StampImageStage(_LOGO), StampImageStage(MultipartFile(b"\x89PNG-other", "logo.png"))
    )

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'logo\.png'"):
        _ = builder.build_payload()


@pytest.mark.parametrize("operation", list(_READING_A_FILE))
def test_a_stage_reading_a_path_naming_no_file_is_refused_naming_the_stage_and_the_path(
    tmp_path: Path, operation: str
) -> None:
    missing = tmp_path / "missing"

    with pytest.raises(
        InvalidBuilderConfigurationError, match=rf"{re.escape(repr(str(missing)))}.*\b{operation}\b"
    ):
        _ = behavior_builder().stages(RotateStage(90), _READING_A_FILE[operation](missing))


def test_a_refused_stage_leaves_the_stages_given_before(tmp_path: Path) -> None:
    builder = behavior_builder().stages(RotateStage(90))

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.stages(InsertStage(MultipartFile(tmp_path / "missing.pdf", "missing.pdf")))

    assert builder.build_payload().body == {"stages": '[{"op":"rotate","angle":90}]'}


def test_a_stage_reading_an_existing_path_is_taken(tmp_path: Path) -> None:
    cover = tmp_path / "cover.pdf"
    _ = cover.write_bytes(b"%PDF-cover")

    builder = behavior_builder().stages(InsertStage(MultipartFile(cover, "cover.pdf")))

    assert builder.build_payload().body["files"] == (MultipartFile(cover, "cover.pdf"),)


def test_stages_given_again_take_the_place_of_those_given_before() -> None:
    builder = behavior_builder().stages(StampImageStage(_LOGO)).stages(RotateStage(180))

    assert builder.build_payload().body == {"stages": '[{"op":"rotate","angle":180}]'}


def test_no_stage_given_leaves_the_field_and_the_stage_files_out() -> None:
    builder = behavior_builder().stages(StampImageStage(_LOGO)).stages()

    assert builder.build_payload().body == {}


def test_stages_are_no_option_an_application_may_configure() -> None:
    assert "stages" not in BehaviorBuilder.configuration_nodes()


def test_stages_hands_back_the_builder() -> None:
    builder = behavior_builder()

    assert builder.stages(RotateStage(90)) is builder

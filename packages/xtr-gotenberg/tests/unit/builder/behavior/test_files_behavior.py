from __future__ import annotations

import unicodedata
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BehaviorBuilder, behavior_builder
from xtr_gotenberg.enumeration import FileOrder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import InsertStage, StampPdfStage
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from xtr_gotenberg.builder.behavior._upload import FileSource

_A = MultipartFile(b"%PDF-a", "a.pdf")
_B = MultipartFile(b"%PDF-b", "b.pdf")

_GIVERS: Final[dict[str, Callable[[BehaviorBuilder], object]]] = {
    "files": lambda builder: builder.files(_A),
    "archives": lambda builder: builder.archives(("docs.zip", b"PK")),
    "downloads": lambda builder: builder.download_from(DownloadFrom("https://example.com/a.pdf")),
}
"""Each way a builder is given a file to work on."""


def _sent(builder: BehaviorBuilder) -> list[str]:
    files = builder.build_payload().body["files"]
    assert isinstance(files, tuple)
    return [file.filename for file in files]


def test_files_are_sent_under_files_in_the_order_given() -> None:
    payload = behavior_builder().files(_B, _A).build_payload()

    assert payload.body == {"files": (_B, _A)}


def test_files_of_every_kind_are_sent_under_the_name_gotenberg_keys_them_by(
    tmp_path: Path,
) -> None:
    path = tmp_path / "report.pdf"
    _ = path.write_bytes(b"%PDF-r")

    builder = behavior_builder().files(path, ("dir/cover.pdf", b"%PDF-c"), _A)

    assert builder.build_payload().body["files"] == (
        MultipartFile(path, "report.pdf"),
        MultipartFile(b"%PDF-c", "cover.pdf"),
        _A,
    )


def test_a_path_given_as_text_is_sent_as_the_file_it_names(tmp_path: Path) -> None:
    path = tmp_path / "report.pdf"
    _ = path.write_bytes(b"%PDF-r")

    builder = behavior_builder().files(str(path))

    assert builder.build_payload().body["files"] == (MultipartFile(path, "report.pdf"),)


def test_a_file_given_as_none_of_the_kinds_a_source_is_is_refused_and_the_files_kept() -> None:
    builder = behavior_builder().files(_A)

    with pytest.raises(InvalidBuilderConfigurationError, match=r"\bbytearray\b"):
        _ = builder.files(_B, cast("FileSource", ("c.pdf", bytearray(b"%PDF-c"))))

    assert _sent(builder) == ["a.pdf"]


def test_files_given_again_take_the_place_of_those_given_before() -> None:
    builder = behavior_builder().files(_A).files(_B)

    assert _sent(builder) == ["b.pdf"]


def test_no_file_given_leaves_none_to_send() -> None:
    builder = behavior_builder().files(_A).files()

    assert builder.build_payload().body == {}


def test_two_files_of_one_name_are_refused_naming_it(tmp_path: Path) -> None:
    elsewhere = tmp_path / "a.pdf"
    _ = elsewhere.write_bytes(b"%PDF-elsewhere")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'a\.pdf'"):
        _ = behavior_builder().files(_A, elsewhere)


def test_a_path_naming_no_file_is_refused_when_given_naming_it(tmp_path: Path) -> None:
    missing = tmp_path / "missing.pdf"

    with pytest.raises(InvalidBuilderConfigurationError, match=r"missing\.pdf"):
        _ = behavior_builder().files(_A, missing)


def test_two_names_gotenberg_composes_into_one_are_refused() -> None:
    composed = ("résumé.pdf", b"%PDF-1")
    decomposed = (unicodedata.normalize("NFD", "résumé.pdf"), b"%PDF-2")

    with pytest.raises(InvalidBuilderConfigurationError, match="résumé"):
        _ = behavior_builder().files(composed, decomposed)


def test_a_file_the_route_does_not_take_is_refused_naming_it_and_what_it_takes() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"\.pdf.*'notes\.docx'"):
        _ = behavior_builder().files(_A, ("notes.docx", b"PK"))


@pytest.mark.parametrize("name", ["REPORT.PDF", "report.Pdf", ".pdf"])
def test_an_extension_is_read_in_any_case(name: str) -> None:
    assert _sent(behavior_builder().files((name, b"%PDF"))) == [name]


@pytest.mark.parametrize("name", ["report", "report.pdf.bak"])
def test_a_name_without_the_extension_taken_is_refused(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError):
        _ = behavior_builder().files((name, b"%PDF"))


def test_a_refused_call_leaves_the_files_given_before() -> None:
    builder = behavior_builder().files(_A)

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.files(_B, ("notes.docx", b"PK"))

    assert _sent(builder) == ["a.pdf"]


def test_files_are_sent_as_named_so_gotenberg_sorts_them_by_name() -> None:
    assert _sent(behavior_builder().files(_B, _A)) == ["b.pdf", "a.pdf"]


def test_files_sorted_by_call_are_sent_prefixed_with_their_rank() -> None:
    builder = behavior_builder().sort_files_by_call().files(_B, _A)

    assert _sent(builder) == ["000001-b.pdf", "000002-a.pdf"]


def test_files_sorted_by_call_keep_their_content() -> None:
    files = behavior_builder().sort_files_by_call().files(_B).build_payload().body["files"]

    assert files == (MultipartFile(b"%PDF-b", "000001-b.pdf"),)


def test_the_order_is_applied_when_the_payload_is_built_whenever_it_was_chosen() -> None:
    builder = behavior_builder().files(_B, _A).sort_files_by_call()

    assert _sent(builder) == ["000001-b.pdf", "000002-a.pdf"]


def test_sorting_by_name_again_sends_the_names_as_given() -> None:
    builder = behavior_builder().sort_files_by_call().files(_B, _A).sort_files_by_name()

    assert _sent(builder) == ["b.pdf", "a.pdf"]


def test_file_order_chooses_either_order() -> None:
    builder = behavior_builder().files(_B, _A).file_order(FileOrder.BY_CALL)

    assert _sent(builder) == ["000001-b.pdf", "000002-a.pdf"]


def test_an_order_chosen_for_one_builder_leaves_the_others_sorting_by_name() -> None:
    _ = behavior_builder().sort_files_by_call()

    assert _sent(behavior_builder().files(_B)) == ["b.pdf"]


def test_files_sorted_by_call_never_rename_the_files_a_stage_reads() -> None:
    cover = MultipartFile(b"%PDF-cover", "cover.pdf")
    letterhead = MultipartFile(b"%PDF-head", "letterhead.pdf")
    builder = (
        behavior_builder()
        .sort_files_by_call()
        .files(_B, _A)
        .stages(InsertStage(cover, at=1), StampPdfStage(letterhead))
    )

    assert _sent(builder) == ["000001-b.pdf", "000002-a.pdf", "cover.pdf", "letterhead.pdf"]


def test_a_stage_file_named_as_a_file_to_work_on_is_refused_when_the_payload_is_built() -> None:
    builder = behavior_builder().files(_A).stages(InsertStage(MultipartFile(b"%PDF-x", "a.pdf")))

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'a\.pdf'"):
        _ = builder.build_payload()


def test_the_order_is_an_option_an_application_may_configure() -> None:
    node = BehaviorBuilder.configuration_nodes()["file_order"]

    assert (node.value_type, node.variadic) == (FileOrder, False)


def test_files_are_no_option_an_application_may_configure() -> None:
    nodes = BehaviorBuilder.configuration_nodes()

    assert "files" not in nodes


def test_a_request_without_a_file_is_refused() -> None:
    builder = behavior_builder()

    with pytest.raises(MissingRequiredFieldError, match="file"):
        builder._require_files()


@pytest.mark.parametrize("give", list(_GIVERS.values()), ids=list(_GIVERS))
def test_a_file_uploaded_unpacked_or_downloaded_is_a_file_to_work_on(
    give: Callable[[BehaviorBuilder], object],
) -> None:
    builder = behavior_builder()
    _ = give(builder)

    builder._require_files()


def test_every_setter_hands_back_the_builder() -> None:
    builder = behavior_builder()

    assert builder.files(_A) is builder
    assert builder.file_order(FileOrder.BY_NAME) is builder
    assert builder.sort_files_by_call() is builder
    assert builder.sort_files_by_name() is builder

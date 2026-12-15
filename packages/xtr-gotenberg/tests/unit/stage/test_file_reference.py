from __future__ import annotations

import unicodedata

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage._file_reference import file_reference, sanitized_filename


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("dir/sub/x.pdf", "x.pdf"),
        ("back\\slash.pdf", "slash.pdf"),
        ("mixed\\dir/last.pdf", "last.pdf"),
    ],
)
def test_only_the_last_segment_after_either_separator_is_kept(name: str, expected: str) -> None:
    assert sanitized_filename(name) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [("tab\there.pdf", "tabhere.pdf"), ("bell\x07.pdf", "bell.pdf"), ("del\x7f.pdf", "del.pdf")],
)
def test_control_characters_are_dropped(name: str, expected: str) -> None:
    assert sanitized_filename(name) == expected


def test_a_decomposed_name_is_composed() -> None:
    decomposed = unicodedata.normalize("NFD", "résumé.pdf")

    assert sanitized_filename(decomposed) == unicodedata.normalize("NFC", "résumé.pdf")


@pytest.mark.parametrize("name", ["a b(1).pdf", "C:colon.pdf", "UPPER.PDF", "été.pdf"])
def test_spaces_punctuation_case_and_letters_of_any_script_are_kept(name: str) -> None:
    assert sanitized_filename(name) == name


def test_a_file_is_referenced_by_its_sanitized_name() -> None:
    upload = MultipartFile(b"%PDF", unicodedata.normalize("NFD", "rés\tumé.pdf"))

    assert file_reference(upload) == unicodedata.normalize("NFC", "résumé.pdf")


def test_a_file_whose_name_holds_only_control_characters_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="no name"):
        _ = file_reference(MultipartFile(b"%PDF", "\x01\x02"))

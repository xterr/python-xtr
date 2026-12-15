from __future__ import annotations

from xtr_gotenberg.testing._guessed_type import guessed_type


def test_a_file_is_taken_to_be_what_its_extension_says() -> None:
    assert guessed_type("report.pdf") == "application/pdf"


def test_a_file_whose_extension_says_nothing_is_taken_to_be_bytes() -> None:
    assert guessed_type("blob.unheard-of") == "application/octet-stream"

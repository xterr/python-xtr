from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.result._content_disposition import disposition_header, file_name_in


@pytest.mark.parametrize(
    ("header", "name"),
    [
        ('attachment; filename="report.pdf"', "report.pdf"),
        ("inline; filename=report.pdf", "report.pdf"),
        ('attachment; filename="a b(1).pdf"', "a b(1).pdf"),
        ('attachment; filename="quote\\"d.pdf"', 'quote"d.pdf'),
        ("attachment; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf", "résumé.pdf"),
        ("attachment; filename*=iso-8859-1'en'%A3%20rates.pdf", "£ rates.pdf"),
        ('ATTACHMENT; FILENAME="report.pdf"', "report.pdf"),
    ],
)
def test_the_name_is_read_out_of_the_header(header: str, name: str) -> None:
    assert file_name_in(header) == name


@pytest.mark.parametrize(
    "header",
    [
        # As Gotenberg 9.14.0 writes a name that is not all ASCII: a stand-in, then the name.
        "attachment; filename=\"r_sum_.pdf\"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf",
        "attachment; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf; filename=\"r_sum_.pdf\"",
    ],
)
def test_the_name_written_in_full_is_preferred_to_its_ascii_stand_in(header: str) -> None:
    assert file_name_in(header) == "résumé.pdf"


def test_a_space_in_a_name_written_in_full_is_read_back() -> None:
    header = (
        "attachment; filename=\"rapport _t_.pdf\"; filename*=UTF-8''rapport%20%C3%A9t%C3%A9.pdf"
    )

    assert file_name_in(header) == "rapport été.pdf"


@pytest.mark.parametrize("header", ["", "attachment", "inline", 'attachment; filename=""'])
def test_a_header_naming_no_file_has_no_name(header: str) -> None:
    assert file_name_in(header) is None


@pytest.mark.parametrize(
    ("disposition", "name", "header"),
    [
        (Disposition.INLINE, "report.pdf", 'inline; filename="report.pdf"'),
        (Disposition.ATTACHMENT, "report.pdf", 'attachment; filename="report.pdf"'),
        (Disposition.ATTACHMENT, "a b(1).pdf", 'attachment; filename="a b(1).pdf"'),
        (Disposition.INLINE, None, "inline"),
        (Disposition.ATTACHMENT, None, "attachment"),
    ],
)
def test_the_header_says_how_the_file_is_received_and_under_which_name(
    disposition: Disposition, name: str | None, header: str
) -> None:
    assert disposition_header(disposition, name) == header


def test_a_name_that_is_not_all_ascii_is_written_in_full_after_a_stand_in() -> None:
    assert disposition_header(Disposition.ATTACHMENT, "résumé été.pdf") == (
        'attachment; filename="r_sum_ _t_.pdf"; '
        "filename*=UTF-8''r%C3%A9sum%C3%A9%20%C3%A9t%C3%A9.pdf"
    )


def test_what_would_end_the_quoted_name_is_escaped() -> None:
    assert disposition_header(Disposition.INLINE, 'a"b\\c.pdf') == (
        'inline; filename="a\\"b\\\\c.pdf"'
    )


def test_a_name_cannot_write_a_header_of_its_own() -> None:
    header = disposition_header(Disposition.INLINE, "a\r\nSet-Cookie: x=1.pdf")

    assert "\r" not in header
    assert "\n" not in header
    assert file_name_in(header) == "a\r\nSet-Cookie: x=1.pdf"


@pytest.mark.parametrize(
    "name",
    [
        "report.pdf",
        "a b(1).pdf",
        "résumé.pdf",
        "rapport été.pdf",
        'quote"d.pdf',
        "100%.pdf",
        "日本語.pdf",
    ],
)
def test_a_name_written_is_the_name_read_back(name: str) -> None:
    assert file_name_in(disposition_header(Disposition.ATTACHMENT, name)) == name

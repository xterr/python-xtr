from __future__ import annotations

from xtr_gotenberg.enumeration import Disposition


def test_each_disposition_is_written_as_content_disposition_names_it() -> None:
    assert [f"{disposition}" for disposition in Disposition] == ["inline", "attachment"]


def test_a_disposition_is_read_back_from_its_value() -> None:
    assert Disposition("attachment") is Disposition.ATTACHMENT

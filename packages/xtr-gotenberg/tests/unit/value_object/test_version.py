from __future__ import annotations

import re

import pytest

from xtr_gotenberg.exception import VersionCompatibilityError
from xtr_gotenberg.value_object import Version


def test_it_reads_a_release_as_gotenberg_writes_it() -> None:
    assert Version.parse("9.14.0") == Version(9, 14, 0)


def test_it_reads_the_suffix_of_a_pre_release() -> None:
    assert Version.parse("9.14.0-rc1") == Version(9, 14, 0, "rc1")


@pytest.mark.parametrize("text", ["9.14.0", "9.14.0-rc.1"])
def test_it_is_written_back_as_it_was_read(text: str) -> None:
    assert str(Version.parse(text)) == text


@pytest.mark.parametrize("text", ["9.14", "v9.14.0", "nine", "9.14.0-", " 9.14.0", ""])
def test_it_refuses_text_that_is_not_a_version_naming_it(text: str) -> None:
    with pytest.raises(
        VersionCompatibilityError, match=f"'{re.escape(text)}' is not a Gotenberg version"
    ):
        _ = Version.parse(text)


@pytest.mark.parametrize(
    ("older", "newer"),
    [
        ("9.13.1", "9.14.0"),
        ("9.14.0", "9.14.1"),
        ("9.14.0", "10.0.0"),
        ("9.2.0", "9.10.0"),
        ("9.14.0-rc1", "9.14.0"),
        ("9.14.0-alpha", "9.14.0-beta"),
    ],
)
def test_it_orders_versions_by_release(older: str, newer: str) -> None:
    assert Version.parse(older) < Version.parse(newer)
    assert Version.parse(newer) > Version.parse(older)


def test_a_version_is_at_least_itself() -> None:
    assert Version.parse("9.14.0") >= Version(9, 14, 0)
    assert Version.parse("9.14.0") <= Version(9, 14, 0)

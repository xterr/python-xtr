"""The test CBOR writer encodes as RFC 8949, appendix A, says."""

from __future__ import annotations

import pytest

from tests.support.cbor import encode


@pytest.mark.parametrize(
    ("value", "encoded"),
    [
        (0, "00"),
        (23, "17"),
        (24, "1818"),
        (100, "1864"),
        (1000, "1903e8"),
        (1000000, "1a000f4240"),
        (1000000000000, "1b000000e8d4a51000"),
        (-1, "20"),
        (-10, "29"),
        (-100, "3863"),
        (-1000, "3903e7"),
        (b"", "40"),
        (b"\x01\x02\x03\x04", "4401020304"),
        ("", "60"),
        ("a", "6161"),
        ("IETF", "6449455446"),
        ("\u00fc", "62c3bc"),
        ([], "80"),
        ([1, 2, 3], "83010203"),
        ({}, "a0"),
        ({1: 2, 3: 4}, "a201020304"),
        ({"a": 1, "b": [2, 3]}, "a26161016162820203"),
        (True, "f5"),
        (False, "f4"),
    ],
)
def test_it_encodes_the_rfc_examples(value: object, encoded: str) -> None:
    assert encode(value).hex() == encoded


def test_map_keys_are_sorted_shorter_encodings_first() -> None:
    assert encode({"bb": 1, -1: 2, 1: 3, "a": 4}).hex() == "a40103200261610462626201"


def test_it_refuses_a_type_it_does_not_write() -> None:
    with pytest.raises(TypeError):
        _ = encode(1.5)

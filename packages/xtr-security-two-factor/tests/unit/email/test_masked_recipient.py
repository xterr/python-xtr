"""Showing an address only as much as its owner recognises it by."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.email._masked_recipient import masked_recipient


@pytest.mark.parametrize(
    ("recipient", "shown"),
    [
        ("ada@example.com", "a***@e***.com"),
        ("jane.doe@mail.example.co.uk", "j***@m***.uk"),
        ("root@localhost", "r***@l***"),
        ("not-an-address", "***"),
    ],
)
def test_only_the_first_letters_and_the_last_label_are_shown(recipient: str, shown: str) -> None:
    assert masked_recipient(recipient) == shown

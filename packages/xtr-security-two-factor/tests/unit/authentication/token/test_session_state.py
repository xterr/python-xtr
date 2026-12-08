"""Reading the fields of a pending token's session state, refusing what is not well formed."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import InvalidArgumentError

from xtr_security_two_factor.authentication.token._session_state import (
    attributes_field,
    firewall_field,
    names_field,
    timestamp_field,
)


def test_the_firewall_is_read() -> None:
    assert firewall_field({"firewall": "main"}) == "main"


@pytest.mark.parametrize("state", [{}, {"firewall": ""}, {"firewall": 1}])
def test_a_firewall_missing_empty_or_not_text_is_refused(state: dict[str, object]) -> None:
    with pytest.raises(InvalidArgumentError, match='"firewall"'):
        _ = firewall_field(state)


def test_the_names_are_read_in_order() -> None:
    assert names_field({"providers": ["totp", "email"]}, "providers") == ["totp", "email"]


@pytest.mark.parametrize("value", [None, "totp", ["totp", 1]])
def test_names_that_are_not_a_list_of_text_are_refused(value: object) -> None:
    with pytest.raises(InvalidArgumentError, match='"prepared"'):
        _ = names_field({"prepared": value}, "prepared")


def test_a_timestamp_is_read() -> None:
    assert timestamp_field({"started_at": 1_700_000_000}, "started_at") == 1_700_000_000


@pytest.mark.parametrize("value", [None, True, 1.5, "1700000000"])
def test_a_timestamp_that_is_no_whole_number_is_refused(value: object) -> None:
    with pytest.raises(InvalidArgumentError, match='"started_at"'):
        _ = timestamp_field({"started_at": value}, "started_at")


def test_the_attributes_are_read_as_a_dictionary_of_their_own() -> None:
    kept: dict[str, object] = {"use_remember_me": True}

    attributes = attributes_field({"attributes": kept})

    assert attributes == kept
    assert attributes is not kept


@pytest.mark.parametrize("value", [None, ["use_remember_me"], {1: True}])
def test_attributes_that_are_no_object_keyed_by_text_are_refused(value: object) -> None:
    with pytest.raises(InvalidArgumentError, match='"attributes"'):
        _ = attributes_field({"attributes": value})

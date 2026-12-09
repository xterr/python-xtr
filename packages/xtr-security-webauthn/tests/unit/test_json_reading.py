"""Every member of a JSON document read and checked before it is used."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._json_reading import (
    json_array,
    json_object,
    known_members,
    member_of,
    optional_bytes,
    optional_integer,
    optional_object,
    optional_text,
    required_bytes,
    required_integer,
    required_text,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidDataError


def test_an_object_is_read_as_one() -> None:
    assert json_object({"a": 1}, "it") == {"a": 1}


@pytest.mark.parametrize("value", [[], "x", None, 1, {1: "a"}])
def test_anything_else_is_no_object(value: object) -> None:
    with pytest.raises(InvalidDataError, match="it"):
        _ = json_object(value, "it")


def test_an_array_is_read_and_an_absent_one_is_empty() -> None:
    assert json_array({"a": [1, 2]}, "a", "it") == [1, 2]
    assert json_array({}, "a", "it") == []
    assert json_array({"a": None}, "a", "it") == []


def test_an_array_member_holding_something_else_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = json_array({"a": "x"}, "a", "it")


def test_text_is_read_and_must_be_text() -> None:
    assert required_text({"a": "x"}, "a", "it") == "x"
    assert optional_text({}, "a", "it") is None
    with pytest.raises(InvalidDataError):
        _ = required_text({}, "a", "it")
    with pytest.raises(InvalidDataError):
        _ = optional_text({"a": 1}, "a", "it")


def test_bytes_are_read_from_strict_base64url() -> None:
    assert required_bytes({"a": "AQI"}, "a", "it") == b"\x01\x02"
    assert optional_bytes({}, "a", "it") is None
    with pytest.raises(InvalidDataError):
        _ = required_bytes({"a": "AQ+I"}, "a", "it")
    with pytest.raises(InvalidDataError):
        _ = required_bytes({"a": ""}, "a", "it")
    with pytest.raises(InvalidDataError):
        _ = optional_bytes({"a": 5}, "a", "it")


def test_an_integer_is_read_and_a_boolean_is_none() -> None:
    assert required_integer({"a": -7}, "a", "it") == -7
    assert optional_integer({}, "a", "it") is None
    with pytest.raises(InvalidDataError):
        _ = optional_integer({"a": True}, "a", "it")
    with pytest.raises(InvalidDataError):
        _ = required_integer({"a": 1.5}, "a", "it")


def test_an_optional_object_is_read_or_none() -> None:
    assert optional_object({"a": {"b": 1}}, "a", "it") == {"b": 1}
    assert optional_object({}, "a", "it") is None
    with pytest.raises(InvalidDataError):
        _ = optional_object({"a": []}, "a", "it")


def test_a_member_of_an_enumeration_is_read_by_its_value() -> None:
    assert member_of(AuthenticatorTransport, "usb", "it") is AuthenticatorTransport.USB


@pytest.mark.parametrize("value", ["teleport", 1, None])
def test_a_value_the_enumeration_lacks_is_refused(value: object) -> None:
    with pytest.raises(InvalidDataError):
        _ = member_of(AuthenticatorTransport, value, "it")


def test_known_members_keep_their_order_and_drop_what_is_unknown() -> None:
    values: list[object] = ["nfc", "teleport", "usb"]

    assert known_members(AuthenticatorTransport, values, "it") == (
        AuthenticatorTransport.NFC,
        AuthenticatorTransport.USB,
    )


def test_known_members_refuse_anything_but_text() -> None:
    with pytest.raises(InvalidDataError):
        _ = known_members(AuthenticatorTransport, ["usb", 1], "it")

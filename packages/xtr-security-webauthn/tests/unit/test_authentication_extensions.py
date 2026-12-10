"""The extensions a ceremony asks for, or a client answers with."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.exception import InvalidDataError


def test_it_holds_none_by_default() -> None:
    extensions = AuthenticationExtensions()

    assert extensions.to_json() == {}
    assert extensions.get("credProps") is None


def test_it_reads_an_extension_by_name() -> None:
    extensions = AuthenticationExtensions({"credProps": {"rk": True}})

    assert extensions.get("credProps") == {"rk": True}


def test_it_keeps_a_copy_the_caller_cannot_change() -> None:
    values: dict[str, object] = {"credProps": {"rk": True}}
    extensions = AuthenticationExtensions(values)

    values["credProps"] = {"rk": False}
    written = extensions.to_json()
    written["credProps"] = None

    assert extensions.get("credProps") == {"rk": True}


def test_a_tuple_is_kept_as_the_list_json_reads_back() -> None:
    assert AuthenticationExtensions({"a": (1, 2)}).to_json() == {"a": [1, 2]}


@pytest.mark.parametrize("value", [b"bytes", float("nan"), {1, 2}])
def test_a_value_json_cannot_write_is_refused(value: object) -> None:
    with pytest.raises(InvalidDataError):
        _ = AuthenticationExtensions({"a": value})


def test_what_it_writes_reads_back() -> None:
    extensions = AuthenticationExtensions({"credProps": True, "prf": {"eval": {"first": "AQ"}}})

    assert AuthenticationExtensions.from_json(extensions.to_json()) == extensions


def test_a_document_that_is_no_object_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = AuthenticationExtensions.from_json(["credProps"])

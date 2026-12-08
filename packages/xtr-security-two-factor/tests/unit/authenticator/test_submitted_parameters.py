"""Reading the values a code submission carries, by the names the form gives them."""

from __future__ import annotations

import pytest

from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authenticator._submitted_parameters import (
    submitted_flag,
    submitted_value,
)

pytestmark = pytest.mark.anyio


async def test_a_field_of_a_submitted_form_is_read() -> None:
    request = a_submission(fields={"_auth_code": "123456"})

    assert await submitted_value(request, "_auth_code", post_only=True) == "123456"


async def test_a_member_of_a_submitted_document_is_read() -> None:
    request = a_submission(fields={"_auth_code": "123456"}, media_type=JSON)

    assert await submitted_value(request, "_auth_code", post_only=True) == "123456"


async def test_the_query_is_not_read_while_the_submission_must_be_a_post() -> None:
    request = a_submission(query={"_auth_code": "654321"}, fields={})

    assert await submitted_value(request, "_auth_code", post_only=True) is None


async def test_the_query_is_read_first_when_the_submission_need_not_be_a_post() -> None:
    request = a_submission(query={"_auth_code": "654321"}, fields={"_auth_code": "123456"})

    assert await submitted_value(request, "_auth_code", post_only=False) == "654321"


async def test_the_body_is_read_when_the_query_carries_nothing() -> None:
    request = a_submission(fields={"_auth_code": "123456"})

    assert await submitted_value(request, "_auth_code", post_only=False) == "123456"


async def test_a_value_that_is_not_text_is_no_value() -> None:
    request = a_submission(fields={"_auth_code": 123456}, media_type=JSON)

    assert await submitted_value(request, "_auth_code", post_only=True) is None


async def test_a_repeated_query_parameter_is_no_value() -> None:
    request = a_submission(query={"_auth_code": ["1", "2"]})

    assert await submitted_value(request, "_auth_code", post_only=False) is None


async def test_a_missing_field_is_no_value() -> None:
    request = a_submission(fields={})

    assert await submitted_value(request, "_auth_code", post_only=True) is None


async def test_a_body_carrying_no_named_field_is_no_value() -> None:
    request = a_submission(fields=None, media_type="text/plain")

    assert await submitted_value(request, "_auth_code", post_only=True) is None


@pytest.mark.parametrize("value", ["1", "true", "On", "YES", True, 1])
async def test_a_field_saying_yes_is_a_yes(value: object) -> None:
    request = a_submission(fields={"_trusted": value})

    assert await submitted_flag(request, "_trusted", post_only=True)


@pytest.mark.parametrize("value", ["", "0", "off", "no", False, 0, 2, None, ["1"]])
async def test_a_field_saying_anything_else_is_a_no(value: object) -> None:
    request = a_submission(fields={"_trusted": value})

    assert not await submitted_flag(request, "_trusted", post_only=True)


async def test_a_missing_field_is_a_no() -> None:
    assert not await submitted_flag(a_submission(fields={}), "_trusted", post_only=True)


async def test_a_body_carrying_no_named_field_is_a_no() -> None:
    request = a_submission(fields=None, media_type="text/plain")

    assert not await submitted_flag(request, "_trusted", post_only=True)


async def test_the_query_says_yes_first_when_any_method_submits() -> None:
    request = a_submission(method="GET", query={"_trusted": "1"}, fields={"_trusted": "0"})

    assert await submitted_flag(request, "_trusted", post_only=False)


async def test_the_query_is_not_read_when_only_a_post_submits() -> None:
    request = a_submission(query={"_trusted": "1"}, fields={})

    assert not await submitted_flag(request, "_trusted", post_only=True)

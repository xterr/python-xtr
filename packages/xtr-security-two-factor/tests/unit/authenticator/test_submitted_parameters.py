"""Reading the values a code submission carries, by the names the form gives them."""

from __future__ import annotations

import pytest

from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authenticator._submitted_parameters import submitted_value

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

"""The three answers of the second step, each with a status of its own."""

from __future__ import annotations

import pytest

from tests.support.answers import FAILED, FINISHED, OWED, Answers
from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

pytestmark = pytest.mark.anyio


async def test_a_finished_sign_in_is_answered_with_its_own_status() -> None:
    response = await Answers().on_authentication_success(a_submission(), a_first_factor_token())

    assert response.get_status_code() == FINISHED


async def test_a_code_still_owed_is_answered_with_its_own_status() -> None:
    response = await Answers().on_authentication_required(a_submission(), a_first_factor_token())

    assert response.get_status_code() == OWED


async def test_a_code_that_failed_is_answered_with_its_own_status() -> None:
    error = InvalidTwoFactorCodeError()

    response = await Answers().on_authentication_failure(a_submission(), error)

    assert response.get_status_code() == FAILED


async def test_every_answer_is_noted_in_the_order_given() -> None:
    noted: list[object] = []
    answers = Answers(noted)

    _ = await answers.on_authentication_required(a_submission(), a_first_factor_token())
    _ = await answers.on_authentication_success(a_submission(), a_first_factor_token())

    assert noted == ["required handler", "success handler"]

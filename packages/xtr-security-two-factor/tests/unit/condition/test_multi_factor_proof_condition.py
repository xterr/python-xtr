"""Skipping the second step after a first factor that already proved several."""

from __future__ import annotations

import pytest

from tests.support.sign_in import a_context, a_passport
from xtr_security_two_factor.condition.multi_factor_proof_condition import (
    MultiFactorProofCondition,
)

pytestmark = pytest.mark.anyio


async def test_a_first_factor_stating_several_factors_skips_the_step() -> None:
    context = a_context(passport=a_passport(methods=("hwk", "user", "mfa")))

    assert not await MultiFactorProofCondition().should_perform_two_factor_authentication(context)


async def test_a_password_goes_through_it() -> None:
    context = a_context(passport=a_passport(methods=("pwd",)))

    assert await MultiFactorProofCondition().should_perform_two_factor_authentication(context)


async def test_a_first_factor_stating_no_method_goes_through_it() -> None:
    context = a_context(passport=a_passport(methods=()))

    assert await MultiFactorProofCondition().should_perform_two_factor_authentication(context)

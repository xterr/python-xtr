"""What decides whether a first factor's success leads to a second step at all."""

from __future__ import annotations

from xtr_security_two_factor.condition.multi_factor_proof_condition import (
    MultiFactorProofCondition,
)
from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)


def test_a_condition_answers_to_it() -> None:
    assert isinstance(MultiFactorProofCondition(), TwoFactorConditionInterface)


def test_an_object_that_decides_nothing_does_not() -> None:
    assert not isinstance(object(), TwoFactorConditionInterface)

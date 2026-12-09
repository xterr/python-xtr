"""Every guard weighing a change of a user's factors honours the one contract."""

from __future__ import annotations

from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)

from tests.support.factor_change_guards import FixedFactorChangeGuard
from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.authentication.recency_factor_change_guard import RecencyFactorChangeGuard


def test_the_recency_guard_honours_the_contract() -> None:
    assert isinstance(
        RecencyFactorChangeGuard(AuthenticationTrustResolver()),
        FactorChangeGuardInterface,
    )


def test_the_test_guard_honours_the_contract() -> None:
    assert isinstance(
        FixedFactorChangeGuard(FactorChangeStanding.RECENT),
        FactorChangeGuardInterface,
    )


def test_an_object_without_a_standing_is_no_guard() -> None:
    assert not isinstance(object(), FactorChangeGuardInterface)

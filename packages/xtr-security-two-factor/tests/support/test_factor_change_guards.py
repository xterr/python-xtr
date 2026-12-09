"""The test guard answers its one standing and records every question."""

from __future__ import annotations

import pytest
from xtr_security_http.authentication import FactorChangeGuardInterface, FactorChangeStanding

from tests.support.enrollments import Enrolling
from tests.support.factor_change_guards import FixedFactorChangeGuard

pytestmark = pytest.mark.anyio


def test_it_honours_the_contract_every_package_asks() -> None:
    assert isinstance(
        FixedFactorChangeGuard(FactorChangeStanding.RECENT),
        FactorChangeGuardInterface,
    )


async def test_it_answers_its_standing_and_records_the_question() -> None:
    token = Enrolling().signed_in()
    user = token.get_user()
    assert user is not None
    guard = FixedFactorChangeGuard(FactorChangeStanding.REAUTHENTICATION_REQUIRED)

    standing = await guard.standing(token, user, "main", "default")

    assert standing is FactorChangeStanding.REAUTHENTICATION_REQUIRED
    assert guard.asked == [(token, user, "main", "default")]

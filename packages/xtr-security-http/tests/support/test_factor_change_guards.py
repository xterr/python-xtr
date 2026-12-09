"""The test guard answers its one standing and records every question."""

from __future__ import annotations

import pytest
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.factor_change_guards import FixedFactorChangeGuard
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.authenticator.token.post_authentication_token import PostAuthenticationToken

pytestmark = pytest.mark.anyio


async def test_it_answers_its_standing_and_records_the_question() -> None:
    user = InMemoryUser("ada")
    token = PostAuthenticationToken(user, "main", roles=())
    guard = FixedFactorChangeGuard(FactorChangeStanding.SECOND_FACTOR_REQUIRED)

    standing = await guard.standing(token, user, "main", "default")

    assert standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED
    assert guard.asked == [(token, user, "main", "default")]

"""The decision a firewall a second step runs on makes over a request."""

from __future__ import annotations

import pytest

from tests.support.decisions import a_decision_manager, an_access_map
from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken

pytestmark = pytest.mark.anyio


async def test_the_rules_match_a_request_by_its_path() -> None:
    attributes, _ = await an_access_map().get_patterns(a_request("/inbox"))

    assert attributes == ("IS_AUTHENTICATED",)


async def test_a_pending_sign_in_is_granted_its_own_paths() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)

    assert await a_decision_manager().decide(pending, ["IS_AUTHENTICATED_2FA_IN_PROGRESS"])


async def test_a_pending_sign_in_is_refused_a_finished_sign_ins_paths() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)

    assert not await a_decision_manager().decide(pending, ["IS_AUTHENTICATED_FULLY"])

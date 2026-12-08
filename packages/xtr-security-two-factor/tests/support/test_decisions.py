"""The rules of a firewall a second step runs on, matched against a request."""

from __future__ import annotations

import pytest

from tests.support.decisions import an_access_map
from tests.support.sign_in import a_request

pytestmark = pytest.mark.anyio


async def test_the_rules_match_a_request_by_its_path() -> None:
    attributes, _ = await an_access_map().get_patterns(a_request("/inbox"))

    assert attributes == ("IS_AUTHENTICATED",)


async def test_the_first_rule_a_request_matches_decides_it() -> None:
    attributes, _ = await an_access_map().get_patterns(a_request("/2fa_check"))

    assert attributes == ("IS_AUTHENTICATED_2FA_IN_PROGRESS",)

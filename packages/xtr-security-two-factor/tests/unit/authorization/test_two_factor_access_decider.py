"""Telling which requests a pending sign-in may make before its second step is done."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import PathRequestMatcher
from xtr_http_message.factory import HttpFactory
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authorization.access_decision_manager import AccessDecisionManager
from xtr_security_core.authorization.access_decision_manager_interface import (
    AccessDecisionManagerInterface,
)
from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter
from xtr_security_core.authorization.voter.role_voter import RoleVoter
from xtr_security_http.access_map import AccessMap
from xtr_security_http.http_utils import HttpUtils

from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.authorization.two_factor_access_decider import TwoFactorAccessDecider
from xtr_security_two_factor.authorization.voter.two_factor_in_progress_voter import (
    TwoFactorInProgressVoter,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.authorization.access_decision import AccessDecision

pytestmark = pytest.mark.anyio

_NOW = 1_700_000_000


@final
class _Manager(AccessDecisionManagerInterface):
    """Grants nothing, and records what it was asked to decide."""

    def __init__(self) -> None:
        self.asked: list[tuple[TokenInterface, tuple[object, ...], object]] = []

    @override
    async def decide(
        self,
        token: TokenInterface,
        attributes: Sequence[object],
        subject: object = None,
        access_decision: AccessDecision | None = None,
    ) -> bool:
        del access_decision
        self.asked.append((token, tuple(attributes), subject))
        return False


def _rules() -> AccessMap:
    """Return the rules of a firewall a second step runs on, the catch-all last."""
    rules = AccessMap()
    for path, attribute in (
        ("^/login", "PUBLIC_ACCESS"),
        ("^/2fa", "IS_AUTHENTICATED_2FA_IN_PROGRESS"),
        ("^/inbox", "IS_AUTHENTICATED"),
        ("^/admin", "ROLE_ADMIN"),
        ("^/", "IS_AUTHENTICATED_FULLY"),
    ):
        rules.add(PathRequestMatcher(path), attribute)
    return rules


def _manager() -> AccessDecisionManager:
    """Return the decision manager a firewall decides with, the second step's voter among them."""
    trust_resolver = TwoFactorAuthenticationTrustResolver(
        AuthenticationTrustResolver(clock=MockClock(datetime.fromtimestamp(_NOW, tz=UTC))),
    )
    return AccessDecisionManager(
        [AuthenticatedVoter(trust_resolver), RoleVoter(), TwoFactorInProgressVoter()],
    )


def _decider(
    access_map: AccessMap | None = None,
    access_decision_manager: AccessDecisionManagerInterface | None = None,
    *,
    logout_path: str | None = "/logout",
) -> TwoFactorAccessDecider:
    return TwoFactorAccessDecider(
        access_map if access_map is not None else _rules(),
        access_decision_manager if access_decision_manager is not None else _manager(),
        HttpUtils(HttpFactory()),
        logout_path=logout_path,
    )


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], _NOW)


async def test_a_public_path_is_open_to_a_pending_sign_in() -> None:
    assert await _decider().is_accessible(a_request("/login"), _pending())


async def test_the_second_steps_own_paths_are_open_to_it() -> None:
    assert await _decider().is_accessible(a_request("/2fa_check"), _pending())


async def test_a_path_open_to_anyone_signed_in_is_open_to_it() -> None:
    assert await _decider().is_accessible(a_request("/inbox"), _pending())


async def test_a_path_needing_a_finished_sign_in_waits_for_the_second_factor() -> None:
    assert not await _decider().is_accessible(a_request("/account"), _pending())


async def test_a_path_needing_a_role_waits_for_the_second_factor() -> None:
    assert not await _decider().is_accessible(a_request("/admin"), _pending())


async def test_a_path_no_rule_names_waits_for_the_second_factor() -> None:
    access_map = AccessMap()
    access_map.add(PathRequestMatcher("^/login"), "PUBLIC_ACCESS")

    assert not await _decider(access_map).is_accessible(a_request("/inbox"), _pending())


async def test_the_logout_path_is_open_whatever_the_rules_ask() -> None:
    assert await _decider().is_accessible(a_request("/logout"), _pending())


async def test_without_a_logout_its_path_is_no_different() -> None:
    decider = _decider(logout_path=None)

    assert not await decider.is_accessible(a_request("/logout"), _pending())


async def test_the_rule_is_decided_for_the_token_over_the_request() -> None:
    manager = _Manager()
    request, pending = a_request("/inbox"), _pending()

    _ = await _decider(access_decision_manager=manager).is_accessible(request, pending)

    assert manager.asked == [(pending, ("IS_AUTHENTICATED",), request)]


async def test_a_public_path_is_open_without_a_decision() -> None:
    manager = _Manager()

    _ = await _decider(access_decision_manager=manager).is_accessible(
        a_request("/login"),
        _pending(),
    )

    assert manager.asked == []

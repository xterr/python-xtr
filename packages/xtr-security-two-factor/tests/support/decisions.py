"""The decision a firewall a second step runs on makes over a request: its rules and voters."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from xtr_clock import MockClock
from xtr_http_foundation import PathRequestMatcher
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authorization.access_decision_manager import AccessDecisionManager
from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter
from xtr_security_core.authorization.voter.role_voter import RoleVoter
from xtr_security_http.access_map import AccessMap

from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.authorization.voter.two_factor_in_progress_voter import (
    TwoFactorInProgressVoter,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["RULES", "a_decision_manager", "an_access_map"]

#: The rules of a firewall a second step runs on, the catch-all last.
RULES: Final[Sequence[tuple[str, str]]] = (
    ("^/login", "PUBLIC_ACCESS"),
    ("^/2fa", "IS_AUTHENTICATED_2FA_IN_PROGRESS"),
    ("^/inbox", "IS_AUTHENTICATED"),
    ("^/admin", "ROLE_ADMIN"),
    ("^/", "IS_AUTHENTICATED_FULLY"),
)


def an_access_map(rules: Sequence[tuple[str, str]] = RULES) -> AccessMap:
    """Return an access map holding ``rules``, each a path pattern and its attribute."""
    access_map = AccessMap()
    for path, attribute in rules:
        access_map.add(PathRequestMatcher(path), attribute)
    return access_map


def a_decision_manager(now: int = 1_700_000_000) -> AccessDecisionManager:
    """Return the decision manager such a firewall decides with, the step's voter among them."""
    trust_resolver = TwoFactorAuthenticationTrustResolver(
        AuthenticationTrustResolver(clock=MockClock(datetime.fromtimestamp(now, tz=UTC))),
    )
    return AccessDecisionManager(
        [AuthenticatedVoter(trust_resolver), RoleVoter(), TwoFactorInProgressVoter()],
    )

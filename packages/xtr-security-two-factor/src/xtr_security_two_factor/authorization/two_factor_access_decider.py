"""Telling which requests a pending sign-in may make before its second step is done."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.authorization.access_decision_manager_interface import (
        AccessDecisionManagerInterface,
    )
    from xtr_security_http.access_map_interface import AccessMapInterface
    from xtr_security_http.http_utils import HttpUtils

__all__ = ["TwoFactorAccessDecider"]


@final
class TwoFactorAccessDecider:
    """Tells whether the firewall's own rules already open a request to a pending sign-in.

    A pending sign-in is held to the paths of its second step, and whatever
    else it asks for waits for the second factor. The firewall's access rules
    say which paths those are:

    - a path open to everyone — ``PUBLIC_ACCESS`` — is open to it;
    - a path whose rule the pending token is granted is open to it: the
      second step's own paths, under ``IS_AUTHENTICATED_2FA_IN_PROGRESS``, and
      any path asking only ``IS_AUTHENTICATED``, which a pending token
      satisfies;
    - the firewall's logout path is always open, so a user may abandon the
      step instead of being sent back to the code form.

    A path that needs a finished sign-in asks for ``IS_AUTHENTICATED_FULLY``, or
    for a role, and a pending token is granted neither. A path no rule names
    waits too: nothing says it is open.

    The logout path is the one the firewall's configuration names, matched the
    way the logout step matches it, rather than generated: generating it would
    mint the logout's forgery token on every request a pending sign-in makes.
    """

    __slots__ = ("_access_decision_manager", "_access_map", "_http_utils", "_logout_path")

    def __init__(
        self,
        access_map: AccessMapInterface,
        access_decision_manager: AccessDecisionManagerInterface,
        http_utils: HttpUtils,
        *,
        logout_path: str | None = None,
    ) -> None:
        """Record the firewall's rules, the decision they are made with, and its logout path.

        Args:
            access_map: The firewall's access rules.
            access_decision_manager: Decides a pending token against a rule.
            http_utils: Matches a request against the logout path.
            logout_path: The path the firewall logs out on, or ``None`` when it
                has no logout.
        """
        self._access_map = access_map
        self._access_decision_manager = access_decision_manager
        self._http_utils = http_utils
        self._logout_path = logout_path

    async def is_accessible(self, request: ServerRequestInterface, token: TokenInterface) -> bool:
        """Tell whether ``request`` is open to the pending sign-in ``token`` stands for.

        Raises:
            InvalidArgumentError: When the logout path is neither an absolute
                path nor an absolute URL.
        """
        attributes, _channel = await self._access_map.get_patterns(request)
        if AuthenticatedVoter.PUBLIC_ACCESS in attributes:
            return True
        if attributes and await self._access_decision_manager.decide(
            token,
            attributes,
            subject=request,
        ):
            return True
        return self._logout_path is not None and self._http_utils.check_request_path(
            request,
            self._logout_path,
        )

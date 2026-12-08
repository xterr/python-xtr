"""Telling which requests a pending sign-in may make before its second step is done."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter

from xtr_security_two_factor.authorization.voter.two_factor_in_progress_voter import (
    TwoFactorInProgressVoter,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_http.access_map_interface import AccessMapInterface
    from xtr_security_http.http_utils import HttpUtils

__all__ = ["TwoFactorAccessDecider"]

#: The attributes whose rule lets a pending sign-in through, each when a rule
#: asks for it alone: a path open to everyone, and a path of the step itself.
_OPEN_TO_A_PENDING_SIGN_IN: Final = frozenset(
    {
        AuthenticatedVoter.PUBLIC_ACCESS,
        TwoFactorInProgressVoter.IS_AUTHENTICATED_2FA_IN_PROGRESS,
    },
)


@final
class TwoFactorAccessDecider:
    """Tells whether a pending sign-in may reach a request before its second step is done.

    A pending sign-in is held to the paths of its second step, and whatever
    else it asks for waits for the second factor. Its firewall's access rules
    say which paths those are, read for what they ask and never decided:

    - a path whose rule asks ``PUBLIC_ACCESS`` alone is open to everyone, a
      pending sign-in too;
    - a path whose rule asks ``IS_AUTHENTICATED_2FA_IN_PROGRESS`` alone is one
      of the step's own;
    - the firewall's logout path is always open, so a user may abandon the
      step instead of being sent back to the code form.

    Any other path waits: one asking for someone signed in, a finished sign-in
    or a role, one asking more than the step's own attribute, and one no rule
    names — nothing says it is open. Deciding a rule would not do: a pending
    token carries the user the first factor proved, so it is granted
    ``IS_AUTHENTICATED``, and a path asking only that would be reached on the
    first factor alone.

    The logout path is the one the firewall's configuration names, matched the
    way the logout step matches it, rather than generated: generating it would
    mint the logout's forgery token on every request a pending sign-in makes.
    """

    __slots__ = ("_access_map", "_http_utils", "_logout_path")

    def __init__(
        self,
        access_map: AccessMapInterface,
        http_utils: HttpUtils,
        *,
        logout_path: str | None = None,
    ) -> None:
        """Record the firewall's rules and its logout path.

        Args:
            access_map: The firewall's access rules.
            http_utils: Matches a request against the logout path.
            logout_path: The path the firewall logs out on, or ``None`` when it
                has no logout.
        """
        self._access_map = access_map
        self._http_utils = http_utils
        self._logout_path = logout_path

    async def is_accessible(self, request: ServerRequestInterface) -> bool:
        """Tell whether a pending sign-in may reach ``request``.

        Raises:
            InvalidArgumentError: When the logout path is neither an absolute
                path nor an absolute URL.
        """
        attributes, _channel = await self._access_map.get_patterns(request)
        if len(attributes) == 1 and attributes[0] in _OPEN_TO_A_PENDING_SIGN_IN:
            return True
        return self._logout_path is not None and self._http_utils.check_request_path(
            request,
            self._logout_path,
        )

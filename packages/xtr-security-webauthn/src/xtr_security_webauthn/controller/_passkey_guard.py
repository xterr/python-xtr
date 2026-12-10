"""What every passkey route asks of a request before it reads or changes a user's passkeys.

The access rule comes first — ``^/account/passkeys`` asks for a fully
authenticated sign-in — and each route checks again, in this order:

1. the firewall serving the request signs users in with a passkey, its realm
   the one the passkeys are kept in; a firewall that does not answers ``404``;
2. the sign-in is finished — neither pending nor remembered — or the request
   is denied, as the firewall denies any;
3. the request was not forged: a ceremony needs a script, so the proof is the
   exact ``application/json`` media type no foreign form can send;
4. the family's guard finds the sign-in may change the user's factors in the
   firewall's realm: one that proved no second factor while the user holds
   one may change nothing; one no longer recent signs in again, the session
   marked as asked to, so a browser trusted to skip the second step does not
   skip it at the next sign-in.

Listing asks the first two alone: it changes nothing.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final

from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.parked_session import parked_session_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util import DEFAULT_CSRF_HEADER, is_unforged

from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)

from ._admitted import Admitted
from ._answers import error_answer, not_found
from ._messages import FORGED, SECOND_FACTOR_NOT_PROVEN, SIGN_IN_AGAIN

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.storage.token_storage_interface import (
        TokenStorageInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authentication.factor_change_guard_interface import (
        FactorChangeGuardInterface,
    )
    from xtr_security_http.firewall_map_interface import FirewallMapInterface

    from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall

__all__ = ["PasskeyGuard", "current_credential_of"]


@final
class PasskeyGuard:
    """Checks a request before a passkey route reads or changes the user's passkeys.

    Built per request, over the request's token storage.
    """

    __slots__ = (
        "_factor_change_guard",
        "_firewall_map",
        "_firewalls",
        "_token_storage",
        "_trust_resolver",
    )

    def __init__(
        self,
        token_storage: TokenStorageInterface,
        firewall_map: FirewallMapInterface,
        firewalls: ServiceLocator[WebauthnFirewall],
        trust_resolver: AuthenticationTrustResolverInterface,
        factor_change_guard: FactorChangeGuardInterface,
    ) -> None:
        """Check requests through these.

        Args:
            token_storage: The request's storage, holding the sign-in.
            firewall_map: Finds the firewall serving the request.
            firewalls: Holds each firewall running passkeys, by its name.
            trust_resolver: Tells a finished sign-in.
            factor_change_guard: The family's guard, weighing whether a
                finished sign-in may change the user's factors: the one every
                package managing factors asks.
        """
        self._token_storage = token_storage
        self._firewall_map = firewall_map
        self._firewalls = firewalls
        self._trust_resolver = trust_resolver
        self._factor_change_guard = factor_change_guard

    async def signed_in(
        self, request: ServerRequestInterface
    ) -> tuple[UserInterface, TokenInterface, WebauthnFirewall] | None:
        """Return the finished sign-in ``request`` carries, on a firewall running passkeys.

        Returns:
            The user, the token and the firewall, or ``None`` when the
            firewall serving the request runs no passkeys.

        Raises:
            AccessDeniedError: When the sign-in is not finished — remembered,
                pending, or none at all.
        """
        context = await self._firewall_map.match(request)
        if context is None or context.name not in self._firewalls:
            return None
        firewall = await self._firewalls.get(context.name)
        token = self._token_storage.get_token()
        user = None if token is None else token.get_user()
        if token is None or user is None or not self._trust_resolver.is_full_fledged(token):
            raise AccessDeniedError("Managing passkeys needs a finished sign-in.")
        return user, token, firewall

    async def admit(
        self, request: ServerRequestInterface, response: Response
    ) -> Admitted | Response:
        """Return what ``request`` may act for, or the answer refusing it.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        signed_in = await self.signed_in(request)
        if signed_in is None:
            return not_found(response)
        user, token, firewall = signed_in
        if not await is_unforged(
            request, None, token_id=None, parameter="_csrf_token", header=DEFAULT_CSRF_HEADER
        ):
            return await error_answer(response, HTTPStatus.FORBIDDEN, "invalid_csrf_token", FORGED)
        session = parked_session_of(request)
        standing = await self._factor_change_guard.standing(
            token, user, firewall.name, firewall.realm
        )
        if standing is FactorChangeStanding.SECOND_FACTOR_REQUIRED:
            return await error_answer(
                response, HTTPStatus.FORBIDDEN, standing.value, SECOND_FACTOR_NOT_PROVEN
            )
        if standing is FactorChangeStanding.REAUTHENTICATION_REQUIRED:
            if session is not None:
                await session.set(
                    SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
                    AuthenticatedVoter.IS_AUTHENTICATED_RECENTLY,
                )
            return await error_answer(response, HTTPStatus.FORBIDDEN, standing.value, SIGN_IN_AGAIN)
        return Admitted(user, token, firewall, session)


def current_credential_of(token: TokenInterface) -> str | None:
    """Return the id, base64url, of the passkey ``token``'s sign-in used, if one did."""
    if not token.has_attribute(WebauthnTokenAttributes.CREDENTIAL_ID):
        return None
    credential_id = token.get_attribute(WebauthnTokenAttributes.CREDENTIAL_ID)
    return credential_id if isinstance(credential_id, str) else None

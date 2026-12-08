"""What a step of the second sign-in runs with: a request, a user, the first factor's outcome."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_message import ServerRequest
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.authenticator.passport.badge.user_badge import UserBadge
from xtr_security_http.authenticator.passport.self_validating_passport import (
    SelfValidatingPassport,
)

from xtr_security_two_factor.authentication_context import AuthenticationContext

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authenticator.passport.passport import Passport

__all__ = ["a_context", "a_first_factor_token", "a_passport", "a_request", "a_user"]

#: The port the test server reports a client connecting from.
_CLIENT_PORT = 50000


def a_request(path: str = "/2fa", address: str | None = None) -> ServerRequest:
    """Return a request for ``path`` on the test server, from ``address`` when one is named."""
    server_params = {"client": (address, _CLIENT_PORT)} if address is not None else None
    return ServerRequest("GET", f"https://testserver{path}", server_params=server_params)


def a_user(identifier: str = "ada", roles: Sequence[str] = ("ROLE_USER",)) -> InMemoryUser:
    """Return a user kept in memory, with ``roles``."""
    return InMemoryUser(identifier, roles=roles)


def a_first_factor_token(
    user: UserInterface | None = None,
    firewall_name: str = "main",
) -> UsernamePasswordToken:
    """Return the token a password proved for ``user``, with the user's roles fixed on it."""
    signed_in = user if user is not None else a_user()
    return UsernamePasswordToken(signed_in, firewall_name, signed_in.get_roles())


def a_passport(
    user: UserInterface | None = None,
    methods: Sequence[str] = (AuthenticationMethod.PASSWORD,),
) -> Passport:
    """Return the passport a first factor was checked with for ``user``, stating ``methods``."""
    checked = user if user is not None else a_user()
    badges = [AuthenticationMethodBadge(*methods)] if methods else []

    def load(identifier: str) -> UserInterface:
        del identifier
        return checked

    return SelfValidatingPassport(UserBadge(checked.get_user_identifier(), load), badges)


def a_context(
    token: TokenInterface | None = None,
    *,
    request: ServerRequest | None = None,
    passport: Passport | None = None,
    firewall_name: str = "main",
    realm: str = "default",
) -> AuthenticationContext:
    """Return the outcome of a first factor that created ``token`` on ``firewall_name``.

    The firewall keeps its users' second factors under ``realm``.
    """
    created = token if token is not None else a_first_factor_token()
    return AuthenticationContext(
        request if request is not None else a_request("/login"),
        created,
        passport if passport is not None else a_passport(created.get_user()),
        firewall_name,
        realm=realm,
    )

"""The outcome of one first factor, handed to what decides the second step."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.exception import InvalidArgumentError

from .authentication_context_interface import AuthenticationContextInterface

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_security_http.authenticator.passport.passport import Passport

__all__ = ["AuthenticationContext"]


@final
class AuthenticationContext(AuthenticationContextInterface):
    """Holds the request, the token and the passport one first factor left behind.

    The user is read off the token once, as the context is built: a first
    factor's token carries the user it authenticated, and one carrying none
    has nobody to ask a second factor of. It is refused here, so no condition
    and no provider has to ask again.
    """

    __slots__ = ("_firewall_name", "_passport", "_realm", "_request", "_token", "_user")

    def __init__(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
        passport: Passport,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> None:
        """Record what the first factor that created ``token`` left behind.

        Args:
            request: The request the first factor arrived with.
            token: The token the first factor created.
            passport: The passport the first factor was checked with.
            firewall_name: The firewall the sign-in runs on.
            realm: The realm the firewall keeps its users' second factors
                under.

        Raises:
            InvalidArgumentError: When ``token`` carries no user, or
                ``firewall_name`` or ``realm`` is empty.
        """
        user = token.get_user()
        if user is None:
            raise InvalidArgumentError(
                "A two-factor authentication context needs a token carrying a user: the second "
                "step proves the user the first one authenticated.",
            )
        if firewall_name == "":
            raise InvalidArgumentError('The "firewall_name" must not be empty.')
        if realm == "":
            raise InvalidArgumentError('The "realm" must not be empty.')
        self._request = request
        self._token = token
        self._passport = passport
        self._user = user
        self._firewall_name = firewall_name
        self._realm = realm

    @override
    def get_request(self) -> ServerRequestInterface:
        """Return the request the first factor arrived with."""
        return self._request

    @override
    def get_token(self) -> TokenInterface:
        """Return the token the first factor created."""
        return self._token

    @override
    def get_passport(self) -> Passport:
        """Return the passport the first factor was checked with."""
        return self._passport

    @override
    def get_user(self) -> UserInterface:
        """Return the user the first factor authenticated."""
        return self._user

    @override
    def get_firewall_name(self) -> str:
        """Return the firewall the sign-in runs on."""
        return self._firewall_name

    @override
    def get_realm(self) -> str:
        """Return the realm the firewall keeps its users' second factors under."""
        return self._realm

"""What a login announces once it settled: its success, through an authenticator."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.exception import AuthenticationError
from xtr_security_http.authenticator.abstract_authenticator import AbstractAuthenticator
from xtr_security_http.authenticator.interactive_authenticator_interface import (
    InteractiveAuthenticatorInterface,
)
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from tests.support.sign_in import a_passport, a_request

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authenticator.passport.passport import Passport

__all__ = ["FirstFactorAuthenticator", "a_login_success"]


@final
class FirstFactorAuthenticator(AbstractAuthenticator, InteractiveAuthenticatorInterface):
    """The interactive authenticator a login of these tests went through, never run itself."""

    __slots__ = ()

    @override
    def supports(self, request: ServerRequestInterface) -> bool:
        """Support nothing: a test hands its login's outcome over ready-made."""
        del request
        return False

    @override
    async def authenticate(self, request: ServerRequestInterface) -> Passport:
        """Refuse: a test never runs this login.

        Raises:
            AuthenticationError: Always.
        """
        del request
        raise AuthenticationError("The login of a test is handed over ready-made.")

    @override
    def is_interactive(self) -> bool:
        """Count the login as the user's own act, as a password typed in is."""
        return True


def a_login_success(
    token: TokenInterface,
    passport: Passport | None = None,
    *,
    request: ServerRequestInterface | None = None,
    previous_token: TokenInterface | None = None,
) -> LoginSuccessEvent:
    """Return the success a login announces once ``token`` is stored, on the ``main`` firewall."""
    return LoginSuccessEvent(
        FirstFactorAuthenticator(),
        passport if passport is not None else a_passport(token.get_user()),
        token,
        request if request is not None else a_request("/login"),
        None,
        "main",
        previous_token,
    )

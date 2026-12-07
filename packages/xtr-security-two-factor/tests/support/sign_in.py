"""What a step of the second sign-in runs with: a request, a user, the first factor's token."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_message import ServerRequest
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["a_first_factor_token", "a_request", "a_user"]


def a_request(path: str = "/2fa") -> ServerRequest:
    """Return a request for ``path`` on the test server."""
    return ServerRequest("GET", f"https://testserver{path}")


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

"""The ``app`` variable: what a template knows about the application rendering it."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_dependency_injection import current_unit_of_work

from .exception import JinjaRuntimeError

if TYPE_CHECKING:
    from collections.abc import Awaitable

    from xtr_security_core import TokenInterface, TokenStorageInterface, UserInterface

__all__ = ["AppVariable"]


@final
class AppVariable:
    """The application a template is rendered by, as ``app``: ``{{ app.environment }}``.

    One instance serves every render, so what belongs to a single request, message or
    command — the authenticated user — is never kept on it: it is read from the unit of
    work open where the template is rendered, the moment the template asks.

    That read is asynchronous, so :attr:`user` and :attr:`token` are awaitables. A template
    rendered by an async environment awaits them for itself — ``{{ app.user }}``,
    ``{{ app.token.get_firewall_name() }}`` — and code awaits them: ``await app.user``.
    """

    __slots__ = ("_debug", "_environment", "_security")

    def __init__(self, environment: str, debug: bool, *, security: bool = False) -> None:
        """Describe an application running in ``environment``.

        Args:
            environment: The environment the application runs in, such as ``"prod"``.
            debug: Whether the application runs in debug mode.
            security: Whether the application authenticates users, so each unit of work
                holds a token storage to read the user from.
        """
        self._environment = environment
        self._debug = debug
        self._security = security

    @property
    def environment(self) -> str:
        """The environment the application runs in, such as ``"prod"``."""
        return self._environment

    @property
    def debug(self) -> bool:
        """Whether the application runs in debug mode."""
        return self._debug

    @property
    def token(self) -> Awaitable[TokenInterface | None]:
        """The token of the current unit of work, or ``None`` before authentication.

        Raises:
            JinjaRuntimeError: If the application does not authenticate users, or no unit
                of work is open.
        """
        return _token_in(self._token_storage("token"))

    @property
    def user(self) -> Awaitable[UserInterface | None]:
        """The user the current token names, or ``None`` before authentication.

        Raises:
            JinjaRuntimeError: If the application does not authenticate users, or no unit
                of work is open.
        """
        return _user_in(self._token_storage("user"))

    def _token_storage(self, variable: str) -> Awaitable[TokenStorageInterface]:
        """Return the token storage of the current unit of work, once resolved.

        Both refusals are raised as the variable is read, before anything is awaited.
        """
        if not self._security:
            raise JinjaRuntimeError(
                f'The "app.{variable}" variable needs authentication: install xtr-security '
                "and activate its bundle."
            )
        unit = current_unit_of_work()
        if unit is None:
            raise JinjaRuntimeError(
                f'The "app.{variable}" variable is read from the current unit of work, and '
                "none is open: render the template while handling a request, a message or "
                "a command."
            )
        # Only an application authenticating users has the package that defines the storage.
        from xtr_security_core import TokenStorageInterface  # noqa: PLC0415 — optional peer

        return unit.get(TokenStorageInterface)


async def _token_in(storage: Awaitable[TokenStorageInterface]) -> TokenInterface | None:
    return (await storage).get_token()


async def _user_in(storage: Awaitable[TokenStorageInterface]) -> UserInterface | None:
    token = (await storage).get_token()
    return None if token is None else token.get_user()

"""``two-factor:disable``: forget every second factor a user holds."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_security_two_factor.service.credentials_revoker_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    CredentialsRevokerInterface,
)

from ._registry import TWO_FACTOR_COMMANDS

__all__ = ["TwoFactorDisableCommand"]


@as_command("two-factor:disable", registry=TWO_FACTOR_COMMANDS)
@final
class TwoFactorDisableCommand:
    """Forgets a user's trusted browsers, codes, authenticator app and email address.

    What an operator runs for a user who lost every factor: the next sign-in
    asks for the password alone, and the user enrols afresh. It goes through
    the revoker, so the trusted browsers go first — interrupted, the user is
    asked for a factor they still hold, never let past one they lost.
    """

    __slots__ = ("_credentials_revoker",)

    def __init__(self, credentials_revoker: CredentialsRevokerInterface) -> None:
        """Forget through ``credentials_revoker``."""
        self._credentials_revoker = credentials_revoker

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user whose factors to forget.")],
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
    ) -> int:
        """Forget every second factor a user holds in a realm."""
        await self._credentials_revoker.revoke_credentials_for_user(realm, user)
        io.success(
            f'Every second factor of "{escape(user)}" in the realm "{escape(realm)}" is forgotten.',
        )

        return ExitCode.SUCCESS

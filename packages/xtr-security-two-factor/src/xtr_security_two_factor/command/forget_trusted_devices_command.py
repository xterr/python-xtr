"""``two-factor:trusted-devices:forget``: stop trusting one browser of a user, or all of them."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_security_two_factor.repository.trusted_device_repository_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    TrustedDeviceManagerInterface,
)

from ._registry import TWO_FACTOR_COMMANDS

__all__ = ["ForgetTrustedDevicesCommand"]


@as_command("two-factor:trusted-devices:forget", registry=TWO_FACTOR_COMMANDS)
@final
class ForgetTrustedDevicesCommand:
    """Stops trusting a browser a user trusted — the one named, or with ``--all`` every one.

    A browser is named by the identifier ``two-factor:trusted-devices:list``
    shows, and forgotten only when it is the user's in the realm: an
    identifier of someone else's is reported as unknown, never forgotten.
    The forgetting goes through the manager, so it is announced as a route's
    is.
    """

    __slots__ = ("_trusted_device_manager", "_trusted_device_repository")

    def __init__(
        self,
        trusted_device_repository: TrustedDeviceRepositoryInterface,
        trusted_device_manager: TrustedDeviceManagerInterface,
    ) -> None:
        """Look browsers up in ``trusted_device_repository``, forget them through the manager."""
        self._trusted_device_repository = trusted_device_repository
        self._trusted_device_manager = trusted_device_manager

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user whose browsers to forget.")],
        identifier: Annotated[
            str | None,
            Argument(help="The browser to forget, as the listing shows it."),
        ] = None,
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
        forget_all: Annotated[
            bool,
            Option(name="--all", help="Forget every browser the user trusted."),
        ] = False,
    ) -> int:
        """Stop trusting one browser of a user, or every one."""
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        if forget_all == (identifier is not None):
            io.error("Name the browser to forget, or pass --all to forget every one; not both.")
            return ExitCode.INVALID
        if identifier is None:
            await self._trusted_device_manager.forget_all(user, realm=realm)
            io.success(f"Every browser {whose} trusted is forgotten.")
            return ExitCode.SUCCESS
        device = await self._trusted_device_repository.find(identifier)
        if device is None or (device.get_realm(), device.get_user_identifier()) != (realm, user):
            io.error(f'{whose} trusted no browser identified as "{escape(identifier)}".')
            return ExitCode.FAILURE
        await self._trusted_device_manager.forget(device)
        io.success(f'The browser "{escape(identifier)}" {whose} trusted is forgotten.')

        return ExitCode.SUCCESS

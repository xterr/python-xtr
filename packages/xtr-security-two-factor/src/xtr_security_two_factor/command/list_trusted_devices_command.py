"""``two-factor:trusted-devices:list``: show the browsers a user trusted."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_security_two_factor.repository.trusted_device_repository_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    TrustedDeviceRepositoryInterface,
)

from ._registry import TWO_FACTOR_COMMANDS

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["ListTrustedDevicesCommand"]

#: The columns of the listing, in order.
_COLUMNS = ("Identifier", "Browser", "Firewall", "Trusted", "Last used", "Until")


@as_command("two-factor:trusted-devices:list", registry=TWO_FACTOR_COMMANDS)
@final
class ListTrustedDevicesCommand:
    """Shows the browsers a user trusted to skip the second step, ended or not.

    Each is shown by the identifier it is stored under — what
    ``two-factor:trusted-devices:forget`` takes — and its label, firewall and
    moments. The identifier alone signs nobody in: the cookie's other half is
    never stored.
    """

    __slots__ = ("_trusted_device_repository",)

    def __init__(self, trusted_device_repository: TrustedDeviceRepositoryInterface) -> None:
        """Read the browsers through ``trusted_device_repository``."""
        self._trusted_device_repository = trusted_device_repository

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user whose browsers to show.")],
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
    ) -> int:
        """Show the browsers a user trusted in a realm."""
        devices = await self._trusted_device_repository.list(realm, user)
        if not devices:
            io.note(f'"{escape(user)}" trusted no browser in the realm "{escape(realm)}".')
            return ExitCode.SUCCESS
        io.table(_COLUMNS, [_row(device) for device in devices])

        return ExitCode.SUCCESS


def _row(device: TrustedDeviceInterface) -> tuple[str, ...]:
    """Return what each column shows of ``device``, ready for a terminal."""
    return (
        escape(device.get_identifier()),
        escape(device.get_label() or "unknown"),
        escape(device.get_firewall()),
        _moment(device.get_created_at()),
        _moment(device.get_last_used_at()),
        _moment(device.get_expires_at()),
    )


def _moment(moment: datetime | None) -> str:
    """Return ``moment`` as a listing shows it, or ``never``."""
    return "never" if moment is None else moment.isoformat(timespec="seconds")

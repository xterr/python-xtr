"""``two-factor:status``: show the second factors a user holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Protocol, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from ._factor_stores import (  # noqa: TC001 — container hydrates this constructor at runtime
    FactorStores,
)
from ._registry import TWO_FACTOR_COMMANDS

if TYPE_CHECKING:
    from datetime import datetime

__all__ = ["TwoFactorStatusCommand"]


@as_command("two-factor:status", registry=TWO_FACTOR_COMMANDS)
@final
class TwoFactorStatusCommand:
    """Shows the second factors a user holds: the app, the address, the codes left, the browsers.

    Only the factors the deployment offers are shown: a factor switched off
    keeps nothing to show. Nothing secret is: whether an app or an email
    address is enrolled and when, how many codes are left, how many browsers
    are trusted. The address itself is never shown.
    """

    __slots__ = ("_factor_stores",)

    def __init__(self, factor_stores: FactorStores) -> None:
        """Read the factors through the stores of the ones the deployment keeps."""
        self._factor_stores = factor_stores

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user to show.")],
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
    ) -> int:
        """Show the second factors a user holds in a realm."""
        stores = self._factor_stores
        rows: list[tuple[str, str]] = []
        if stores.totp_credential_repository is not None:
            confirmed = await stores.totp_credential_repository.find(realm, user)
            pending = await stores.totp_credential_repository.find_pending(realm, user)
            rows.append(("Authenticator app", _described(confirmed, pending)))
        if stores.email_credential_repository is not None:
            confirmed = await stores.email_credential_repository.find(realm, user)
            pending = await stores.email_credential_repository.find_pending(realm, user)
            rows.append(("Email address", _described(confirmed, pending)))
        if stores.backup_code_repository is not None:
            unused = await stores.backup_code_repository.find_unused(realm, user)
            rows.append(("Backup codes left", str(len(unused))))
        if stores.trusted_device_repository is not None:
            devices = await stores.trusted_device_repository.list(realm, user)
            rows.append(("Trusted browsers", str(len(devices))))
        io.title(f'Second factors of "{escape(user)}" in the realm "{escape(realm)}"')
        if not rows:
            io.note("This deployment offers no second factor it keeps.")
            return ExitCode.SUCCESS
        io.table(("Factor", "State"), rows)

        return ExitCode.SUCCESS


class _Enrolled(Protocol):
    """A factor enrolled in two steps, as the status reads it: an app or an address."""

    def get_created_at(self) -> datetime: ...

    def get_confirmed_at(self) -> datetime | None: ...


def _described(
    confirmed: _Enrolled | None,
    pending: _Enrolled | None,
) -> str:
    """Say whether the factor is enrolled and since when, and whether another was begun."""
    begun = None if pending is None else f"begun {pending.get_created_at().isoformat()}"
    confirmed_at = None if confirmed is None else confirmed.get_confirmed_at()
    if confirmed_at is None:
        return "none" if begun is None else f"{begun}, never confirmed"
    if begun is None:
        return f"confirmed {confirmed_at.isoformat()}"
    return f"confirmed {confirmed_at.isoformat()}; another {begun}, not confirmed yet"

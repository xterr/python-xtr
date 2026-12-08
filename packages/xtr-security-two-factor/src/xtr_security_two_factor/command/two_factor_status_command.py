"""``two-factor:status``: show the second factors a user holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from ._factor_stores import (  # noqa: TC001 — container hydrates this constructor at runtime
    FactorStores,
)
from ._registry import TWO_FACTOR_COMMANDS

if TYPE_CHECKING:
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

__all__ = ["TwoFactorStatusCommand"]


@as_command("two-factor:status", registry=TWO_FACTOR_COMMANDS)
@final
class TwoFactorStatusCommand:
    """Shows the second factors a user holds: the app, the backup codes left, the trusted browsers.

    Only the factors the deployment offers are shown: a factor switched off
    keeps nothing to show. Nothing secret is: whether an app is enrolled and
    when, how many codes are left, how many browsers are trusted.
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


def _described(
    confirmed: TotpCredentialInterface | None,
    pending: TotpCredentialInterface | None,
) -> str:
    """Say whether an app is enrolled and since when, and whether another was begun."""
    begun = None if pending is None else f"begun {pending.get_created_at().isoformat()}"
    confirmed_at = None if confirmed is None else confirmed.get_confirmed_at()
    if confirmed_at is None:
        return "none" if begun is None else f"{begun}, never confirmed"
    if begun is None:
        return f"confirmed {confirmed_at.isoformat()}"
    return f"confirmed {confirmed_at.isoformat()}; another {begun}, not confirmed yet"

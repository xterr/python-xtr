"""``two-factor:status``: show the second factors a user holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Protocol, final

from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape

from xtr_security_two_factor.email._masked_recipient import masked_recipient

from ._factor_stores import (  # noqa: TC001 — container hydrates this constructor at runtime
    FactorStores,
)
from ._registry import TWO_FACTOR_COMMANDS

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import datetime

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

__all__ = ["TwoFactorStatusCommand"]


@as_command("two-factor:status", registry=TWO_FACTOR_COMMANDS)
@final
class TwoFactorStatusCommand:
    """Shows the second factors a user holds: the app, the address, the codes left, the browsers.

    Only the factors the deployment offers are shown: a factor switched off
    keeps nothing to show. Nothing secret is: whether an app or an email
    address is enrolled and when, how many codes are left, how many browsers
    are trusted. An address is shown masked — ``a***@e***.com``, as the code
    page shows it — enough for the user on the phone to recognise it, too
    little to read it off a terminal or a log.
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
            app = await stores.totp_credential_repository.find(realm, user)
            app_begun = await stores.totp_credential_repository.find_pending(realm, user)
            rows.append(("Authenticator app", _described(app, app_begun)))
        if stores.email_credential_repository is not None:
            address = await stores.email_credential_repository.find(realm, user)
            address_begun = await stores.email_credential_repository.find_pending(realm, user)
            rows.append(("Email address", _described(address, address_begun, _masked)))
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


def _masked(address: EmailCredentialInterface) -> str:
    """Return the address an enrolment is of, masked as the code page shows it."""
    return masked_recipient(address.get_recipient())


def _described[T: _Enrolled](
    confirmed: T | None,
    pending: T | None,
    named: Callable[[T], str] | None = None,
) -> str:
    """Say whether the factor is enrolled and since when, and whether another was begun.

    Args:
        confirmed: The factor the user holds, or ``None``.
        pending: The factor begun and not confirmed yet, or ``None``.
        named: What tells one factor of its kind from another, written after
            each — an address, masked — or ``None`` for nothing.
    """

    def shown(factor: T) -> str:
        return "" if named is None else f" ({escape(named(factor))})"

    begun = (
        None if pending is None else f"begun {pending.get_created_at().isoformat()}{shown(pending)}"
    )
    confirmed_at = None if confirmed is None else confirmed.get_confirmed_at()
    if confirmed is None or confirmed_at is None:
        return "none" if begun is None else f"{begun}, never confirmed"
    held = f"confirmed {confirmed_at.isoformat()}{shown(confirmed)}"
    if begun is None:
        return held
    return f"{held}; another {begun}, not confirmed yet"

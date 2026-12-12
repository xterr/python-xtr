"""Forgetting every second factor a user holds, in one call."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["CredentialsRevokerInterface"]


@runtime_checkable
class CredentialsRevokerInterface(Protocol):
    """Forgets every second factor a user holds in a realm.

    An administrative operation, and one the sign-in itself never asks for: a
    lost phone, an account recovery or an administrator's reset all have to
    take back what the user enrolled and what they trusted — the authenticator
    app, the backup codes, the trusted browsers — and none of them arrives as
    a sign-in.

    Awaitable, and it reports nothing: the honest answer is "everything that
    could be forgotten has been", and a count would invite a caller to read
    zero as a failure.

    Announcing is part of the contract: once forgotten, each kind of factor
    the user held — ``trusted_device``, ``backup_codes``, ``totp``,
    ``email`` — is announced as removed on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`, on the main
    dispatcher, the email one naming the address confirmed until then as
    where its notice goes. Whoever called — a console command, an account
    recovery — the user is told, and a security stamp changed. A revoker the
    application provides in place of the bundle's announces the same way;
    one that does not leaves the user untold.
    """

    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        """Forget every second factor ``user_identifier`` holds in ``realm``."""
        ...

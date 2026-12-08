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
    """

    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        """Forget every second factor ``user_identifier`` holds in ``realm``."""
        ...

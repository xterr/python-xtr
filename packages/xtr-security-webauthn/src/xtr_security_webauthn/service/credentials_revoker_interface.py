"""Forgetting every passkey a user holds, in one call."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["CredentialsRevokerInterface"]


@runtime_checkable
class CredentialsRevokerInterface(Protocol):
    """Forgets every passkey a user holds in a realm, and the entity they sign in.

    An administrative operation, and one a sign-in never asks for: a lost
    device, an account recovery or an administrator's reset all have to take
    back what the user registered, and none of them arrives as a sign-in.

    Awaitable, and it reports nothing: the honest answer is "everything that
    could be forgotten has been", and a count would invite a caller to read
    zero as a failure.

    Announcing is part of the contract: once a user has lost at least one
    passkey, an implementation announces it on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent`, as a ``passkey``
    ``removed``, so the user is told whoever forgot them. A revoker of the
    application's own — the one ``persistence.credentials_revoker`` names —
    announces too: nothing around it does.
    """

    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        """Forget every passkey ``user_identifier`` holds in ``realm``, and their entity."""
        ...

"""Whether the credential is kept on the authenticator, found without a username."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["ResidentKeyRequirement"]


@unique
class ResidentKeyRequirement(StrEnum):
    """Whether a new credential is kept by the authenticator, so it can sign in without a username.

    A credential the authenticator keeps — a discoverable credential, what
    users know as a passkey — is offered by the browser before anyone types a
    name; one it does not keep must be named to it by the server.
    """

    REQUIRED = "required"
    """Make a discoverable credential or none."""

    PREFERRED = "preferred"
    """Make a discoverable credential where the authenticator has room for one."""

    DISCOURAGED = "discouraged"
    """Make a credential the server names back to the authenticator."""

"""The console commands: show a user's passkeys, remove one, forget them all.

- :class:`ListCredentialsCommand` — ``webauthn:credentials:list``.
- :class:`RemoveCredentialCommand` — ``webauthn:credentials:remove``.
- :class:`WebauthnDisableCommand` — ``webauthn:disable``.

Each needs the console package, which the console bundle brings: the bundle
registers them only while that bundle is active. They announce nothing: an
administrator's change is no user's, and no notice follows it.
"""

from __future__ import annotations

from .list_credentials_command import ListCredentialsCommand
from .remove_credential_command import RemoveCredentialCommand
from .webauthn_disable_command import WebauthnDisableCommand

__all__ = ["ListCredentialsCommand", "RemoveCredentialCommand", "WebauthnDisableCommand"]

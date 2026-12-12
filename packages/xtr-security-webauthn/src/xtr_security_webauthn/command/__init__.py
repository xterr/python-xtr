"""The console commands: show a user's passkeys, remove one, forget them all — and two for dev.

- :class:`ListCredentialsCommand` — ``webauthn:credentials:list``.
- :class:`RemoveCredentialCommand` — ``webauthn:credentials:remove``.
- :class:`WebauthnDisableCommand` — ``webauthn:disable``.
- :class:`WebauthnDevRegisterCommand` — ``webauthn:dev:register``, ``dev`` alone.
- :class:`WebauthnDevAssertCommand` — ``webauthn:dev:assert``, ``dev`` alone.

Each needs the console package, which the console bundle brings: the bundle
registers them only while that bundle is active, and the two dev commands only
in the ``dev`` environment, which they check again before reading anything. The
administrator's commands change passkeys through the same services as the
routes, so every change they make announces itself on the family's
:class:`~xtr_security_http.event.FactorChangedEvent` and the user is told of it.
The dev registration stores its fabricated passkey itself, no ceremony to run,
and announces it itself, as a registration is.
"""

from __future__ import annotations

from .list_credentials_command import ListCredentialsCommand
from .remove_credential_command import RemoveCredentialCommand
from .webauthn_dev_assert_command import WebauthnDevAssertCommand
from .webauthn_dev_register_command import WebauthnDevRegisterCommand
from .webauthn_disable_command import WebauthnDisableCommand

__all__ = [
    "ListCredentialsCommand",
    "RemoveCredentialCommand",
    "WebauthnDevAssertCommand",
    "WebauthnDevRegisterCommand",
    "WebauthnDisableCommand",
]

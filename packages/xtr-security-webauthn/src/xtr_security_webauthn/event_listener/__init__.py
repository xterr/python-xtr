"""The listeners a passkey sign-in and the sessions it starts run through.

:class:`CheckWebauthnCredentialsListener` checks every step of the assertion
when the firewall checks the passport; :class:`DropPendingRegistrationListener`
drops a session's pending registrations when it signs in or out; and
:class:`PasskeyTokenRefreshListener` signs a session out once the passkey it
signed in with is removed.
"""

from __future__ import annotations

from .check_webauthn_credentials_listener import CheckWebauthnCredentialsListener
from .drop_pending_registration_listener import DropPendingRegistrationListener
from .passkey_token_refresh_listener import PasskeyTokenRefreshListener

__all__ = [
    "CheckWebauthnCredentialsListener",
    "DropPendingRegistrationListener",
    "PasskeyTokenRefreshListener",
]

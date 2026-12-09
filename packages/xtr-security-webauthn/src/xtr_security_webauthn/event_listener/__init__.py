"""The listeners a passkey sign-in runs through.

:class:`CheckWebauthnCredentialsListener` checks every step of the assertion
when the firewall checks the passport.
"""

from __future__ import annotations

from .check_webauthn_credentials_listener import CheckWebauthnCredentialsListener

__all__ = ["CheckWebauthnCredentialsListener"]

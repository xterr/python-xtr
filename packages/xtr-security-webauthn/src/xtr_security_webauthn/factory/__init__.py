"""The factory a firewall's passkey sign-in is built through.

:class:`WebauthnAuthenticatorFactory` is opened on the security family as the
authenticator key ``webauthn``: a firewall listing a
:class:`~xtr_security_webauthn.bundle.WebauthnAuthenticatorConfig` gains the
passkey sign-in, its options listener and its listeners.
"""

from __future__ import annotations

from .webauthn_authenticator_factory import WebauthnAuthenticatorFactory

__all__ = ["WebauthnAuthenticatorFactory"]

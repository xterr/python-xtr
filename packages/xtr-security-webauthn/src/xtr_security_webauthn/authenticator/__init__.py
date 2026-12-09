"""The authenticator a firewall signs a user in with a passkey through.

:class:`WebauthnAuthenticator` sends an unauthenticated request to the
firewall's login page; :class:`FallbackWebauthnAuthenticator`, for a firewall
without one, answers it ``401`` in JSON.
"""

from __future__ import annotations

from .fallback_webauthn_authenticator import FallbackWebauthnAuthenticator
from .webauthn_authenticator import WebauthnAuthenticator

__all__ = ["FallbackWebauthnAuthenticator", "WebauthnAuthenticator"]

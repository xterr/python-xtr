"""The configuration a firewall's second step is built from.

:class:`TwoFactorAuthenticatorConfig` is the configuration an application lists
under a firewall's ``authenticators`` to give it a second step.
"""

from __future__ import annotations

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig

__all__ = ["TwoFactorAuthenticatorConfig"]

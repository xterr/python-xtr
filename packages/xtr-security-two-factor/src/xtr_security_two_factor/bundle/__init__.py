"""The configuration a firewall's second step is built from.

:class:`TwoFactorAuthenticatorConfig` is the configuration an application lists
under a firewall's ``authenticators`` to give it a second step, and
:class:`TwoFactorThrottlingConfig` how many codes that step lets an account try.
"""

from __future__ import annotations

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_throttling_config import TwoFactorThrottlingConfig

__all__ = ["TwoFactorAuthenticatorConfig", "TwoFactorThrottlingConfig"]

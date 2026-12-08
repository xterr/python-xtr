"""The factory wiring a firewall's second step into the security bundle.

:class:`TwoFactorFactory` turns a firewall's
:class:`~xtr_security_two_factor.bundle.TwoFactorAuthenticatorConfig` into the
step's authenticator, its answers and its listeners.
"""

from __future__ import annotations

from .two_factor_factory import TwoFactorFactory

__all__ = ["TwoFactorFactory"]

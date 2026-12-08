"""The bundle wiring the second step into an application, and the configuration it reads.

:class:`TwoFactorBundle` registers what every firewall's second step is built
over and opens the firewall key ``two_factor``, configured by a
:class:`TwoFactorConfig`. :class:`TwoFactorAuthenticatorConfig` is the
configuration an application lists under a firewall's ``authenticators`` to
give it a second step, and :class:`TwoFactorThrottlingConfig` how many codes
that step lets an account try. A condition's service carries
:data:`TWO_FACTOR_CONDITION_TAG` to be asked whether a second step starts.
"""

from __future__ import annotations

from ._tagged_services import TWO_FACTOR_CONDITION_TAG
from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_bundle import TwoFactorBundle
from .two_factor_config import TwoFactorConfig
from .two_factor_throttling_config import TwoFactorThrottlingConfig

__all__ = [
    "TWO_FACTOR_CONDITION_TAG",
    "TwoFactorAuthenticatorConfig",
    "TwoFactorBundle",
    "TwoFactorConfig",
    "TwoFactorThrottlingConfig",
]

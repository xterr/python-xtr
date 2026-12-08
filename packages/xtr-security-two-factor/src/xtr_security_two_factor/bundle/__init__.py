"""The bundle wiring the second step into an application, and the configuration it reads.

:class:`TwoFactorBundle` registers what every firewall's second step is built
over and opens the firewall key ``two_factor``, configured by a
:class:`TwoFactorConfig`. :class:`TwoFactorAuthenticatorConfig` is the
configuration an application lists under a firewall's ``authenticators`` to
give it a second step, and :class:`TwoFactorThrottlingConfig` how many codes
that step lets an account try. A condition's service carries
:data:`TWO_FACTOR_CONDITION_TAG` to be asked whether a second step starts.

Where the users' second factors live is the configuration's ``persistence``:
:class:`OrmPersistenceConfig`, :class:`InMemoryPersistenceConfig` or
:class:`CustomPersistenceConfig`. Which class each stored model is — :class:`TotpCredentialConfig`,
:class:`BackupCodeConfig`, :class:`TrustedDeviceConfig` — is a setting of its own.
Codes from an authenticator app are offered with :class:`TotpConfig`, backup
codes with :class:`BackupCodesConfig`.
"""

from __future__ import annotations

from ._tagged_services import TWO_FACTOR_CONDITION_TAG
from .backup_code_config import BackupCodeConfig
from .backup_codes_config import BackupCodesConfig
from .persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from .totp_config import TotpConfig
from .totp_credential_config import TotpCredentialConfig
from .trusted_device_config import TrustedDeviceConfig
from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_bundle import TwoFactorBundle
from .two_factor_config import TwoFactorConfig
from .two_factor_throttling_config import TwoFactorThrottlingConfig

__all__ = [
    "TWO_FACTOR_CONDITION_TAG",
    "BackupCodeConfig",
    "BackupCodesConfig",
    "CustomPersistenceConfig",
    "InMemoryPersistenceConfig",
    "OrmPersistenceConfig",
    "TotpConfig",
    "TotpCredentialConfig",
    "TrustedDeviceConfig",
    "TwoFactorAuthenticatorConfig",
    "TwoFactorBundle",
    "TwoFactorConfig",
    "TwoFactorThrottlingConfig",
]

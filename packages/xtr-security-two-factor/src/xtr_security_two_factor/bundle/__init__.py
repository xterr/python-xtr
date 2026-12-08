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
:class:`CustomPersistenceConfig`. Which class each stored model is —
:class:`TotpCredentialConfig`, :class:`BackupCodeConfig`,
:class:`TrustedDeviceConfig`, :class:`EmailCredentialConfig`,
:class:`EmailAuthCodeConfig` — is a setting of its own. Codes from an
authenticator app are offered with :class:`TotpConfig`, backup codes with
:class:`BackupCodesConfig`, codes sent by email with :class:`EmailConfig`, how
many of them may be sent with :class:`EmailSendLimitConfig`. The step's own
enrolment routes are switched on with :class:`EnrollmentConfig`.
"""

from __future__ import annotations

from ._tagged_services import TWO_FACTOR_CONDITION_TAG
from .backup_code_config import BackupCodeConfig
from .backup_codes_config import BackupCodesConfig
from .email_auth_code_config import EmailAuthCodeConfig
from .email_config import EmailConfig
from .email_credential_config import EmailCredentialConfig
from .email_send_limit_config import EmailSendLimitConfig
from .enrollment_config import EnrollmentConfig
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
    "EmailAuthCodeConfig",
    "EmailConfig",
    "EmailCredentialConfig",
    "EmailSendLimitConfig",
    "EnrollmentConfig",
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

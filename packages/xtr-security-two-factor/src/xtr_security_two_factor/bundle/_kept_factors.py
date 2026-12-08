"""Which of the users' second factors a deployment keeps, read off its configuration.

Each factor is a feature of its own — an authenticator app, backup codes,
trusted browsers, codes by email — and a factor switched off has no
repository, no table and no part in the revoker. Every reader of the
persistence asks this one answer, so the wiring, the stores an application
names and the stand-ins refusing without a persistence never disagree on it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from .two_factor_config import TwoFactorConfig

__all__ = ["KeptFactors"]


@final
@dataclass(frozen=True, slots=True)
class KeptFactors:
    """Whether a deployment keeps each of the stored factors.

    Attributes:
        totp_credentials: The authenticator-app enrolments, kept while
            ``totp`` is enabled.
        backup_codes: The backup codes, kept while ``backup_codes`` is
            enabled.
        trusted_devices: The trusted browsers, kept while
            ``trusted_device`` is enabled.
        email: The email addresses and the codes sent to them, kept while
            ``email`` is enabled.
    """

    totp_credentials: bool = True
    backup_codes: bool = True
    trusted_devices: bool = True
    email: bool = True

    @classmethod
    def of(cls, config: TwoFactorConfig) -> KeptFactors:
        """Return the factors ``config`` switches on."""
        return cls(
            totp_credentials=config.totp.enabled,
            backup_codes=config.backup_codes.enabled,
            trusted_devices=config.trusted_device.enabled,
            email=config.email.enabled,
        )

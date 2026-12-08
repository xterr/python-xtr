"""Backup codes as a second factor, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

__all__ = ["BackupCodesConfig"]


@dataclass(frozen=True, slots=True)
class BackupCodesConfig:
    """Whether users may finish a second step with a backup code, and how many they are issued.

    Off unless switched on. Switched on, the bundle registers the manager
    issuing and spending the codes, the hasher they are kept under — argon2id,
    a hasher of the step's own, under the qualifier ``two_factor`` — and, on
    every firewall running the step, the listener accepting a backup code
    wherever a provider's code is asked for.

    A backup code finishes a step a provider started: a user with backup codes
    and no provider enrolled is asked for nothing.

    Attributes:
        enabled: Whether backup codes are offered.
        count: How many codes a set has.

    Raises:
        InvalidConfigurationError: When ``count`` is not positive.
    """

    enabled: bool = False
    count: int = 10

    def __post_init__(self) -> None:
        """Refuse a set with no code in it."""
        if self.count < 1:
            raise InvalidConfigurationError(
                f'The setting "backup_codes.count" is {self.count}; a set has one code at least.',
            )

"""What the second step's passport carries."""

from __future__ import annotations

from .badge import TrustedDeviceBadge
from .credentials import TwoFactorCodeCredentials

__all__ = ["TrustedDeviceBadge", "TwoFactorCodeCredentials"]

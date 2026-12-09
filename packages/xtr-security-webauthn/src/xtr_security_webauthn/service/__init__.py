"""What the package does across its stores, for an administrator rather than a sign-in."""

from __future__ import annotations

from .credentials_revoker import CredentialsRevoker
from .credentials_revoker_interface import CredentialsRevokerInterface

__all__ = ["CredentialsRevoker", "CredentialsRevokerInterface"]

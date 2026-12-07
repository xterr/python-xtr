"""The conditions a first factor's success must meet before a second step starts.

- :class:`TwoFactorConditionInterface` — one reason a sign-in may skip its
  second step.
- :class:`TwoFactorConditionRegistry` — asks them all in order, and announces a
  skipped step.
- :class:`AuthenticatedTokenCondition` — only after the kinds of first factor
  that ask for one.
- :class:`IpWhitelistCondition` — not from an address the application trusts.
- :class:`MultiFactorProofCondition` — not after a first factor that already
  proved several.
"""

from __future__ import annotations

from .authenticated_token_condition import AuthenticatedTokenCondition
from .ip_whitelist_condition import IpWhitelistCondition
from .multi_factor_proof_condition import MultiFactorProofCondition
from .two_factor_condition_interface import TwoFactorConditionInterface
from .two_factor_condition_registry import TwoFactorConditionRegistry

__all__ = [
    "AuthenticatedTokenCondition",
    "IpWhitelistCondition",
    "MultiFactorProofCondition",
    "TwoFactorConditionInterface",
    "TwoFactorConditionRegistry",
]

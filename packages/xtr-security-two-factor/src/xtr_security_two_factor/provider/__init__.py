"""The providers of the second step, and what starts, orders and prepares them.

- :class:`TwoFactorProviderInterface` — one way of proving the second factor.
- :class:`TwoFactorProviderRegistry` — the providers registered, by name.
- :class:`TwoFactorProviderInitiator` — holds a first factor's token back when
  the user has a second factor to prove.
- :class:`TwoFactorProviderDeciderInterface` and :class:`TwoFactorProviderDecider`
  — which provider a pending sign-in asks for first.
- :class:`PreparationRecorderInterface` and :class:`TokenPreparationRecorder` —
  which providers of a pending sign-in were prepared.
- :class:`TwoFactorProviderPreparationListener` — asks for a provider to be
  prepared at the moments its firewall chose;
  :func:`prepare_two_factor_provider_for_the_form` prepares it as the code form
  is announced, and :func:`prepare_two_factor_provider` once the response is
  decided for every other moment.
"""

from __future__ import annotations

from .preparation_recorder_interface import PreparationRecorderInterface
from .prepare_two_factor_provider import (
    prepare_two_factor_provider,
    prepare_two_factor_provider_for_the_form,
)
from .token_preparation_recorder import TokenPreparationRecorder
from .two_factor_provider_decider import TwoFactorProviderDecider
from .two_factor_provider_decider_interface import TwoFactorProviderDeciderInterface
from .two_factor_provider_initiator import TwoFactorProviderInitiator
from .two_factor_provider_interface import TwoFactorProviderInterface
from .two_factor_provider_preparation_listener import TwoFactorProviderPreparationListener
from .two_factor_provider_registry import TwoFactorProviderRegistry

__all__ = [
    "PreparationRecorderInterface",
    "TokenPreparationRecorder",
    "TwoFactorProviderDecider",
    "TwoFactorProviderDeciderInterface",
    "TwoFactorProviderInitiator",
    "TwoFactorProviderInterface",
    "TwoFactorProviderPreparationListener",
    "TwoFactorProviderRegistry",
    "prepare_two_factor_provider",
    "prepare_two_factor_provider_for_the_form",
]

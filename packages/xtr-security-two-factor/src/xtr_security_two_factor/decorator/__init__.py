"""The decorators the second step reads off an application's classes.

:func:`as_two_factor_provider` declares a provider class under the name a
pending token waits on it by; :func:`two_factor_providers_declared_on` reads
the declaration back, and :data:`TWO_FACTOR_PROVIDER_TAG` is the tag a
declared provider's service carries.
"""

from __future__ import annotations

from .as_two_factor_provider import (
    TWO_FACTOR_PROVIDER_TAG,
    as_two_factor_provider,
    two_factor_providers_declared_on,
)

__all__ = ["TWO_FACTOR_PROVIDER_TAG", "as_two_factor_provider", "two_factor_providers_declared_on"]

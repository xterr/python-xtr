"""A provider class declared under a name, and the method it records its proof under."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["TwoFactorProviderDeclaration"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorProviderDeclaration:
    """What :func:`~xtr_security_two_factor.decorator.as_two_factor_provider` records on a class.

    Attributes:
        alias: The name a pending token waits on the provider by.
        method: The method the provider records its proof under — the one
            its ``get_authentication_method`` returns.
    """

    alias: str
    method: str

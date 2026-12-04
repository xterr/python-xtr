"""Every error this library raises, all deriving from the contract's :class:`TranslationError`.

:class:`TranslationError` and :class:`InvalidArgumentError` are the contract's own, re-exported
so a caller catching them from here catches exactly what a library written against
``xtr-translation-contracts`` catches.
"""

from __future__ import annotations

from xtr_translation_contracts import InvalidArgumentError, TranslationError

from .incomplete_dsn_error import IncompleteDsnError
from .invalid_resource_error import InvalidResourceError
from .logic_error import LogicError
from .missing_required_option_error import MissingRequiredOptionError
from .not_found_resource_error import NotFoundResourceError
from .provider_error import ProviderError
from .provider_error_interface import ProviderErrorInterface
from .unsupported_scheme_error import UnsupportedSchemeError

__all__ = [
    "IncompleteDsnError",
    "InvalidArgumentError",
    "InvalidResourceError",
    "LogicError",
    "MissingRequiredOptionError",
    "NotFoundResourceError",
    "ProviderError",
    "ProviderErrorInterface",
    "TranslationError",
    "UnsupportedSchemeError",
]

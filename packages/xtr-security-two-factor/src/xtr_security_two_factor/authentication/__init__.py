"""Authentication for the second step: the pending token, how it is trusted, and the answers.

The pending token, its factory and the marks the step leaves on a token live in
:mod:`.token`; :class:`TwoFactorAuthenticationTrustResolver` tells every reader
of the trust resolver that a pending sign-in is not a finished one.

The step's three answers, each in a browser's form and a JSON client's:

- a finished sign-in — :class:`DefaultAuthenticationSuccessHandler` and
  :class:`JsonAuthenticationSuccessHandler`;
- a code that failed — :class:`DefaultAuthenticationFailureHandler` and
  :class:`JsonAuthenticationFailureHandler`;
- a code still owed — :class:`AuthenticationRequiredHandlerInterface`, answered
  by :class:`DefaultAuthenticationRequiredHandler` and
  :class:`JsonAuthenticationRequiredHandler`.
"""

from __future__ import annotations

from .authentication_required_handler_interface import AuthenticationRequiredHandlerInterface
from .default_authentication_failure_handler import DefaultAuthenticationFailureHandler
from .default_authentication_required_handler import DefaultAuthenticationRequiredHandler
from .default_authentication_success_handler import DefaultAuthenticationSuccessHandler
from .json_authentication_failure_handler import JsonAuthenticationFailureHandler
from .json_authentication_required_handler import JsonAuthenticationRequiredHandler
from .json_authentication_success_handler import JsonAuthenticationSuccessHandler
from .token import (
    TwoFactorToken,
    TwoFactorTokenAttributes,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
    TwoFactorTokenInterface,
)
from .two_factor_authentication_trust_resolver import TwoFactorAuthenticationTrustResolver

__all__ = [
    "AuthenticationRequiredHandlerInterface",
    "DefaultAuthenticationFailureHandler",
    "DefaultAuthenticationRequiredHandler",
    "DefaultAuthenticationSuccessHandler",
    "JsonAuthenticationFailureHandler",
    "JsonAuthenticationRequiredHandler",
    "JsonAuthenticationSuccessHandler",
    "TwoFactorAuthenticationTrustResolver",
    "TwoFactorToken",
    "TwoFactorTokenAttributes",
    "TwoFactorTokenFactory",
    "TwoFactorTokenFactoryInterface",
    "TwoFactorTokenInterface",
]

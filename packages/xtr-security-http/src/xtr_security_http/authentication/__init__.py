"""Running a firewall's authenticators, and the handlers around a login.

Also the security-level policy that decides which authentication failures are
hidden from the client, and the helpers that apply it; and the guard weighing
whether a finished sign-in may change what protects a user's account.
"""

from __future__ import annotations

from ._sensitive import is_sensitive, mask
from .authentication_failure_handler_interface import AuthenticationFailureHandlerInterface
from .authentication_success_handler_interface import AuthenticationSuccessHandlerInterface
from .authentication_utils import AuthenticationUtils
from .authenticator_manager import AuthenticatorManager
from .authenticator_manager_interface import AuthenticatorManagerInterface
from .custom_authentication_failure_handler import CustomAuthenticationFailureHandler
from .custom_authentication_success_handler import CustomAuthenticationSuccessHandler
from .default_authentication_failure_handler import DefaultAuthenticationFailureHandler
from .default_authentication_success_handler import DefaultAuthenticationSuccessHandler
from .expose_security_level import ExposeSecurityLevel
from .factor_change_guard_interface import FactorChangeGuardInterface
from .factor_change_standing import FactorChangeStanding
from .recency_factor_change_guard import RecencyFactorChangeGuard
from .user_authenticator_interface import UserAuthenticatorInterface

__all__ = [
    "AuthenticationFailureHandlerInterface",
    "AuthenticationSuccessHandlerInterface",
    "AuthenticationUtils",
    "AuthenticatorManager",
    "AuthenticatorManagerInterface",
    "CustomAuthenticationFailureHandler",
    "CustomAuthenticationSuccessHandler",
    "DefaultAuthenticationFailureHandler",
    "DefaultAuthenticationSuccessHandler",
    "ExposeSecurityLevel",
    "FactorChangeGuardInterface",
    "FactorChangeStanding",
    "RecencyFactorChangeGuard",
    "UserAuthenticatorInterface",
    "is_sensitive",
    "mask",
]

"""The errors the second sign-in step raises, one family under one base.

Every error derives from :class:`TwoFactorError`, itself a
:class:`~xtr_security_core.exception.SecurityError`, so one
``except SecurityError`` still catches everything the security family raises.
The ones a user meets while a code is checked also derive from
:class:`~xtr_security_core.exception.AuthenticationError`, which the firewall
answers with the failure handler instead of a server error.

- :class:`TwoFactorError` — the base of them all.
- :class:`InvalidTwoFactorCodeError` — a wrong code.
- :class:`ReusedTwoFactorCodeError` — a code accepted before, submitted again.
- :class:`ExpiredTwoFactorAuthenticationError` — a pending sign-in kept too long.
- :class:`TwoFactorProviderNotFoundError` — a code checked for a provider nobody
  registered.
- :class:`TwoFactorProviderMethodMismatchError` — a provider recording its proof
  under another method than it was declared with.
- :class:`UnknownTwoFactorProviderError` — a provider name nothing knows.
- :class:`TwoFactorProviderLogicError` — a provider used out of order.
- :class:`UnexpectedTokenError` — a token that is not pending, where one was
  expected.
- :class:`InvalidConfigurationError` — a setting the application must supply,
  missing or unusable.
- :class:`InvalidArgumentError` — a value the storage cannot keep as asked.
- :class:`SecretDecryptionError` — a stored secret that does not decrypt.
- :class:`AuthCodeNotSentError` — an email the mailer could not send.
- :class:`InvalidRecipientError` — an address enrolled that is no email address.
"""

from __future__ import annotations

from .auth_code_not_sent_error import AuthCodeNotSentError
from .expired_two_factor_authentication_error import ExpiredTwoFactorAuthenticationError
from .invalid_argument_error import InvalidArgumentError
from .invalid_configuration_error import InvalidConfigurationError
from .invalid_recipient_error import InvalidRecipientError
from .invalid_two_factor_code_error import InvalidTwoFactorCodeError
from .reused_two_factor_code_error import ReusedTwoFactorCodeError
from .secret_decryption_error import SecretDecryptionError
from .two_factor_error import TwoFactorError
from .two_factor_provider_logic_error import TwoFactorProviderLogicError
from .two_factor_provider_method_mismatch_error import TwoFactorProviderMethodMismatchError
from .two_factor_provider_not_found_error import TwoFactorProviderNotFoundError
from .unexpected_token_error import UnexpectedTokenError
from .unknown_two_factor_provider_error import UnknownTwoFactorProviderError

__all__ = [
    "AuthCodeNotSentError",
    "ExpiredTwoFactorAuthenticationError",
    "InvalidArgumentError",
    "InvalidConfigurationError",
    "InvalidRecipientError",
    "InvalidTwoFactorCodeError",
    "ReusedTwoFactorCodeError",
    "SecretDecryptionError",
    "TwoFactorError",
    "TwoFactorProviderLogicError",
    "TwoFactorProviderMethodMismatchError",
    "TwoFactorProviderNotFoundError",
    "UnexpectedTokenError",
    "UnknownTwoFactorProviderError",
]

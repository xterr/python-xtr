"""The errors the passkey package raises, one family under one base.

Every error derives from :class:`WebauthnError`, itself a
:class:`~xtr_security_core.exception.SecurityError`, so one
``except SecurityError`` still catches everything the security family raises.
The ones met while a passport is checked also derive from
:class:`~xtr_security_core.exception.AuthenticationError`, which the firewall
answers with the failure answer instead of a server error.

- :class:`WebauthnError` — the base of them all.
- :class:`InvalidDataError` — a value that is not what WebAuthn's data says it
  must be: a malformed credential, an option out of range.
- :class:`AuthenticatorResponseVerificationError` — a response that failed a
  check of the ceremony; its public text is the family's generic one.
- :class:`InvalidUserHandleError` — a user handle that is not the credential's.
- :class:`CounterError` — a signature counter that went backwards.
- :class:`AttestationStatementError` — an attestation that does not verify.
- :class:`UnknownCredentialError` — a credential id the server holds no passkey
  for, carrying the id so the page can tell the browser to forget it.
- :class:`CredentialAlreadyRegisteredError` — a credential id some user holds.
- :class:`RegistrationConflictError` — a user's first registration, lost to
  another made at the same time.
- :class:`UnsupportedFeatureError` — something WebAuthn allows that the package
  does not accept.
- :class:`InvalidConfigurationError` — a setting the application must supply,
  missing or unusable.
"""

from __future__ import annotations

from .attestation_statement_error import AttestationStatementError
from .authenticator_response_verification_error import AuthenticatorResponseVerificationError
from .counter_error import CounterError
from .credential_already_registered_error import CredentialAlreadyRegisteredError
from .invalid_configuration_error import InvalidConfigurationError
from .invalid_data_error import InvalidDataError
from .invalid_user_handle_error import InvalidUserHandleError
from .registration_conflict_error import RegistrationConflictError
from .unknown_credential_error import UnknownCredentialError
from .unsupported_feature_error import UnsupportedFeatureError
from .webauthn_error import WebauthnError

__all__ = [
    "AttestationStatementError",
    "AuthenticatorResponseVerificationError",
    "CounterError",
    "CredentialAlreadyRegisteredError",
    "InvalidConfigurationError",
    "InvalidDataError",
    "InvalidUserHandleError",
    "RegistrationConflictError",
    "UnknownCredentialError",
    "UnsupportedFeatureError",
    "WebauthnError",
]

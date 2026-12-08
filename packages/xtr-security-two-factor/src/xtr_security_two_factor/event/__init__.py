"""The events announced as the second sign-in step runs.

Each derives the event contract's :class:`~xtr_event_dispatcher_contracts.Event`
and is dispatched under its class's name, so a listener subscribes to the
class; every one of them names the firewall it happened on.

- The moments of a step — :class:`TwoFactorAuthenticationRequiredEvent`,
  :class:`TwoFactorAuthenticationFormEvent`,
  :class:`TwoFactorAuthenticationAttemptEvent`,
  :class:`TwoFactorAuthenticationSuccessEvent`,
  :class:`TwoFactorAuthenticationFailureEvent`,
  :class:`TwoFactorAuthenticationCompleteEvent` and
  :class:`TwoFactorAuthenticationSkippedEvent` — share
  :class:`TwoFactorAuthenticationEvent`: the request, the token, the firewall.
- The checks of a code — :class:`TwoFactorCodeCheckEvent`,
  :class:`TwoFactorCodeValidEvent`, :class:`TwoFactorCodeInvalidEvent` and
  :class:`TwoFactorCodeReusedEvent` — share :class:`TwoFactorCodeEvent`: the
  user, the code, the firewall.
- :class:`BackupCodeConsumedEvent`, :class:`TrustedDeviceAddedEvent`,
  :class:`TrustedDeviceTheftEvent` and :class:`EmailCodeSentEvent` carry what
  their moment needs — the last the realm rather than a firewall, since a code
  may be emailed outside any.
- :class:`TwoFactorEnrolledEvent` and :class:`TwoFactorRemovedEvent` announce a
  change of a user's factors, naming the realm too.

:class:`~xtr_security_two_factor.two_factor_authentication_events.TwoFactorAuthenticationEvents`
holds the name each one is dispatched under.
"""

from __future__ import annotations

from .backup_code_consumed_event import BackupCodeConsumedEvent
from .email_code_sent_event import EmailCodeSentEvent
from .trusted_device_added_event import TrustedDeviceAddedEvent
from .trusted_device_theft_event import TrustedDeviceTheftEvent
from .two_factor_authentication_attempt_event import TwoFactorAuthenticationAttemptEvent
from .two_factor_authentication_complete_event import TwoFactorAuthenticationCompleteEvent
from .two_factor_authentication_event import TwoFactorAuthenticationEvent
from .two_factor_authentication_failure_event import TwoFactorAuthenticationFailureEvent
from .two_factor_authentication_form_event import TwoFactorAuthenticationFormEvent
from .two_factor_authentication_required_event import TwoFactorAuthenticationRequiredEvent
from .two_factor_authentication_skipped_event import TwoFactorAuthenticationSkippedEvent
from .two_factor_authentication_success_event import TwoFactorAuthenticationSuccessEvent
from .two_factor_code_check_event import TwoFactorCodeCheckEvent
from .two_factor_code_event import TwoFactorCodeEvent
from .two_factor_code_invalid_event import TwoFactorCodeInvalidEvent
from .two_factor_code_reused_event import TwoFactorCodeReusedEvent
from .two_factor_code_valid_event import TwoFactorCodeValidEvent
from .two_factor_enrolled_event import TwoFactorEnrolledEvent
from .two_factor_removed_event import TwoFactorRemovedEvent

__all__ = [
    "BackupCodeConsumedEvent",
    "EmailCodeSentEvent",
    "TrustedDeviceAddedEvent",
    "TrustedDeviceTheftEvent",
    "TwoFactorAuthenticationAttemptEvent",
    "TwoFactorAuthenticationCompleteEvent",
    "TwoFactorAuthenticationEvent",
    "TwoFactorAuthenticationFailureEvent",
    "TwoFactorAuthenticationFormEvent",
    "TwoFactorAuthenticationRequiredEvent",
    "TwoFactorAuthenticationSkippedEvent",
    "TwoFactorAuthenticationSuccessEvent",
    "TwoFactorCodeCheckEvent",
    "TwoFactorCodeEvent",
    "TwoFactorCodeInvalidEvent",
    "TwoFactorCodeReusedEvent",
    "TwoFactorCodeValidEvent",
    "TwoFactorEnrolledEvent",
    "TwoFactorRemovedEvent",
]

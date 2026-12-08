"""The names the two-factor events are dispatched under."""

from __future__ import annotations

from typing import Final, final

from xtr_event_dispatcher_contracts import event_name_of

from .event.backup_code_consumed_event import BackupCodeConsumedEvent
from .event.email_code_sent_event import EmailCodeSentEvent
from .event.trusted_device_added_event import TrustedDeviceAddedEvent
from .event.trusted_device_theft_event import TrustedDeviceTheftEvent
from .event.two_factor_authentication_attempt_event import TwoFactorAuthenticationAttemptEvent
from .event.two_factor_authentication_complete_event import TwoFactorAuthenticationCompleteEvent
from .event.two_factor_authentication_failure_event import TwoFactorAuthenticationFailureEvent
from .event.two_factor_authentication_form_event import TwoFactorAuthenticationFormEvent
from .event.two_factor_authentication_required_event import TwoFactorAuthenticationRequiredEvent
from .event.two_factor_authentication_skipped_event import TwoFactorAuthenticationSkippedEvent
from .event.two_factor_authentication_success_event import TwoFactorAuthenticationSuccessEvent
from .event.two_factor_code_check_event import TwoFactorCodeCheckEvent
from .event.two_factor_code_invalid_event import TwoFactorCodeInvalidEvent
from .event.two_factor_code_reused_event import TwoFactorCodeReusedEvent
from .event.two_factor_code_valid_event import TwoFactorCodeValidEvent
from .event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from .event.two_factor_removed_event import TwoFactorRemovedEvent

__all__ = ["TwoFactorAuthenticationEvents"]


@final
class TwoFactorAuthenticationEvents:
    """One name per two-factor event, for listeners registered by name.

    An event is keyed by the qualified name of its class, so a listener declared
    on a typed parameter and one registered under the matching constant here are
    registered for the same event. The constants serve where a class cannot be
    written — a listener whose event is chosen at runtime, a subscriber mapping
    names to methods.
    """

    REQUIRE: Final[str] = event_name_of(TwoFactorAuthenticationRequiredEvent)
    """A pending sign-in reached a path it may not use before its second step."""

    FORM: Final[str] = event_name_of(TwoFactorAuthenticationFormEvent)
    """The code form was requested while the second step is pending."""

    ATTEMPT: Final[str] = event_name_of(TwoFactorAuthenticationAttemptEvent)
    """A code was submitted, before anything checked it."""

    SUCCESS: Final[str] = event_name_of(TwoFactorAuthenticationSuccessEvent)
    """A code proved one provider."""

    FAILURE: Final[str] = event_name_of(TwoFactorAuthenticationFailureEvent)
    """A code did not prove the current provider."""

    COMPLETE: Final[str] = event_name_of(TwoFactorAuthenticationCompleteEvent)
    """The step asks for no other provider: the user is fully signed in."""

    SKIPPED: Final[str] = event_name_of(TwoFactorAuthenticationSkippedEvent)
    """A condition kept the second step from starting."""

    CHECK: Final[str] = event_name_of(TwoFactorCodeCheckEvent)
    """A code is about to be handed to the provider that checks it."""

    CODE_VALID: Final[str] = event_name_of(TwoFactorCodeValidEvent)
    """The provider accepted the code."""

    CODE_INVALID: Final[str] = event_name_of(TwoFactorCodeInvalidEvent)
    """The provider refused the code."""

    CODE_REUSED: Final[str] = event_name_of(TwoFactorCodeReusedEvent)
    """A code accepted before was submitted again."""

    BACKUP_CODE_CONSUMED: Final[str] = event_name_of(BackupCodeConsumedEvent)
    """A backup code finished a second step and is spent."""

    TRUSTED_DEVICE_ADDED: Final[str] = event_name_of(TrustedDeviceAddedEvent)
    """The user trusted a browser to skip the second step for a while."""

    TRUSTED_DEVICE_THEFT: Final[str] = event_name_of(TrustedDeviceTheftEvent)
    """A replaced trust cookie came back: someone else holds a copy."""

    EMAIL_CODE_SENT: Final[str] = event_name_of(EmailCodeSentEvent)
    """A code was sent to the user's email address."""

    ENROLLED: Final[str] = event_name_of(TwoFactorEnrolledEvent)
    """A user enrolled a second factor, replaced one, or was issued backup codes."""

    REMOVED: Final[str] = event_name_of(TwoFactorRemovedEvent)
    """A user removed a second factor."""

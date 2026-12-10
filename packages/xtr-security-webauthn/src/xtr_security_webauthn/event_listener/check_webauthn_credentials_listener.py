"""The listener checking every step of a passkey sign-in's assertion on the passport check."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock
from xtr_event_dispatcher import EventSubscriberInterface
from xtr_security_core.exception import AuthenticationError, BadCredentialsError
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.util import base64url

from xtr_security_webauthn._digest import digest
from xtr_security_webauthn._masked import masked
from xtr_security_webauthn._proof_methods import proof_methods
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.authenticator.passport.credentials.webauthn_credentials import (
    WebauthnCredentials,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceLocator
    from xtr_event_dispatcher import SubscribedEvents
    from xtr_security_http.authenticator.passport.passport import Passport

    from xtr_security_webauthn.assertion_result import AssertionResult
    from xtr_security_webauthn.authenticator_assertion_response_validator import (
        AuthenticatorAssertionResponseValidator,
    )
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )

__all__ = ["PRIORITY", "CheckWebauthnCredentialsListener"]

PRIORITY: Final = 120
"""Just below the password check's 128, which touches no passkey credentials."""


@final
class CheckWebauthnCredentialsListener(EventSubscriberInterface):
    """Checks a passkey sign-in's assertion through every step of the ceremony, and counts it.

    The authenticator found the record and checked the signature once; here
    the assertion goes through every step WebAuthn asks of a sign-in — the
    signature again among them — against the options it answers. The sign-in
    is then counted on the record by one conditional write, which refuses the
    second of two submissions of one assertion and a replay of the challenge
    accepted last. Only then are the credentials resolved, with the methods
    the sign-in proved and what the assertion said set on the passport for
    the token.

    Every refusal is an authentication error carrying the family's generic
    message; the step that refused goes to the log and the failure event.
    """

    __slots__ = ("_assertion_validators", "_clock", "_credential_records")

    def __init__(
        self,
        assertion_validators: ServiceLocator[AuthenticatorAssertionResponseValidator],
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        *,
        clock: ClockInterface | None = None,
    ) -> None:
        """Check through the validator, and count through the store; both reached when used.

        Args:
            assertion_validators: The sign-in's ceremony.
            credential_records: Where the passkeys are kept.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._assertion_validators = assertion_validators
        self._credential_records = credential_records
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @classmethod
    @override
    def get_subscribed_events(cls) -> Mapping[str | type, SubscribedEvents]:
        """Check the passport just below the password check."""
        return {CheckPassportEvent: [("check_passport", PRIORITY)]}

    async def check_passport(self, event: CheckPassportEvent) -> None:
        """Run the ceremony over the passkey credentials a passport carries, and count the sign-in.

        Raises:
            AuthenticationError: When a step refuses the assertion, or the
                sign-in was counted already — a replay, or the loser of a race.
        """
        passport = event.get_passport()
        credentials = passport.get_badge(WebauthnCredentials)
        if credentials is None or credentials.is_resolved():
            return
        result = await self._checked(credentials)
        record = credentials.get_record()
        options = credentials.get_options_item().options
        records = await self._credential_records.get(None)
        counted = await records.record_usage(
            record,
            expected_usage_count=record.get_usage_count(),
            challenge_digest=digest(options.challenge),
            sign_count=result.sign_count,
            backup_state=result.backup_state,
            uv_initialized=result.uv_initialized,
            used_at=self._clock.now(),
        )
        if not counted:
            raise BadCredentialsError(
                f"The sign-in of the passkey {masked(record.get_credential_id())} was counted "
                "already: a replay, or the loser of a race."
            )
        _record_proof(passport, credentials, result)
        credentials.mark_resolved()

    async def _checked(self, credentials: WebauthnCredentials) -> AssertionResult:
        """Return what the assertion proved once every step passed.

        Raises:
            AuthenticationError: When a step refuses it; an error of the
                package's that is no authentication error is turned into the
                generic one.
        """
        item = credentials.get_options_item()
        options = item.options
        if not isinstance(options, PublicKeyCredentialRequestOptions):
            raise BadCredentialsError("The options taken are no sign-in's.")
        validator = await self._assertion_validators.get(None)
        owner = item.user_entity
        try:
            return await validator.check(
                credentials.get_record(),
                credentials.get_credential(),
                options,
                user_handle=None if owner is None else owner.get_user_handle(),
            )
        except WebauthnError as error:
            if isinstance(error, AuthenticationError):
                raise
            raise BadCredentialsError(f"The assertion was refused: {error}") from error


def _record_proof(
    passport: Passport, credentials: WebauthnCredentials, result: AssertionResult
) -> None:
    """Add the methods the sign-in proved, and set what the assertion said for the token."""
    _ = passport.add_badge(
        AuthenticationMethodBadge(
            *proof_methods(credentials.get_record(), user_verified=result.user_verified)
        )
    )
    for name, value in (
        (WebauthnTokenAttributes.CREDENTIAL_ID, base64url(result.credential_id)),
        (WebauthnTokenAttributes.USER_HANDLE, base64url(result.user_handle)),
        (WebauthnTokenAttributes.USER_PRESENT, result.user_present),
        (WebauthnTokenAttributes.USER_VERIFIED, result.user_verified),
        (WebauthnTokenAttributes.BACKUP_ELIGIBLE, result.backup_eligible),
        (WebauthnTokenAttributes.BACKUP_STATE, result.backup_state),
    ):
        passport.set_attribute(name, value)

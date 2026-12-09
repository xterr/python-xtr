"""A sign-in's response checked by every step, and what it proved."""

from __future__ import annotations

import hmac
from typing import TYPE_CHECKING, final

from xtr_logging_contracts import EXCEPTION_KEY, NullLogger

from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.assertion_result import AssertionResult
from xtr_security_webauthn.event import (
    AuthenticatorAssertionResponseValidationFailedEvent,
    AuthenticatorAssertionResponseValidationSucceededEvent,
    BackupStatusChangedEvent,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError

if TYPE_CHECKING:
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
        CeremonyStepManagerFactory,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

__all__ = ["AuthenticatorAssertionResponseValidator"]


@final
class AuthenticatorAssertionResponseValidator:
    """Checks a sign-in's response through every step against the stored record.

    Pure: it changes nothing — whoever signs the user in stores what the
    :class:`~xtr_security_webauthn.assertion_result.AssertionResult` says, once,
    and refuses a replay there. Success and refusal are announced, and a
    passkey whose backup state changed before the success; a refusal is also
    logged, the credential id masked, and raised as it was.
    """

    __slots__ = ("_ceremony", "_event_dispatcher", "_logger")

    def __init__(
        self,
        ceremony_step_manager_factory: CeremonyStepManagerFactory,
        event_dispatcher: EventDispatcherInterface,
        *,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Check sign-ins through the factory's sign-in ceremony.

        Args:
            ceremony_step_manager_factory: Builds the ceremony, over the
                configured origins, counter checker and signature verifier.
            event_dispatcher: Where success, refusal and backup changes are
                announced.
            logger: Where a refusal is logged. Defaults to nowhere.
        """
        self._ceremony = ceremony_step_manager_factory.request_ceremony()
        self._event_dispatcher: EventDispatcherInterface = event_dispatcher
        self._logger: LoggerInterface = logger if logger is not None else NullLogger()

    async def check(
        self,
        record: CredentialRecordInterface,
        credential: PublicKeyCredential,
        options: PublicKeyCredentialRequestOptions,
        *,
        user_handle: bytes | None,
    ) -> AssertionResult:
        """Check ``credential`` against ``record`` and ``options``; return what it proved.

        Args:
            record: The stored record of the credential the response names.
            credential: The credential the browser posted.
            options: The options the sign-in was started with.
            user_handle: The handle of the user a username-first sign-in was
                started for; ``None`` for a usernameless one.

        Raises:
            AuthenticatorResponseVerificationError: When a step refuses it, or
                ``record`` is not the record of the credential posted for the
                relying party the options name.
        """
        try:
            _refuse_another_record(record, credential, options)
            context = self._ceremony.check(
                credential, options, record=record, user_handle=user_handle
            )
        except WebauthnError as error:
            self._logger.notice(
                "A passkey sign-in was refused.",
                {"credential_id": masked(credential.raw_id), EXCEPTION_KEY: error},
            )
            _ = await self._event_dispatcher.dispatch(
                AuthenticatorAssertionResponseValidationFailedEvent(
                    credential, options, record, error
                )
            )
            raise
        data = context.authenticator_data
        result = AssertionResult(
            credential_id=record.get_credential_id(),
            user_handle=record.get_user_handle(),
            sign_count=data.sign_count,
            user_present=data.user_present,
            user_verified=data.user_verified,
            backup_eligible=data.backup_eligible,
            backup_state=data.backup_state,
            uv_initialized=record.is_uv_initialized() or data.user_verified,
        )
        if data.backup_state != record.is_backed_up():
            _ = await self._event_dispatcher.dispatch(
                BackupStatusChangedEvent(record, record.is_backed_up(), data.backup_state)
            )
        _ = await self._event_dispatcher.dispatch(
            AuthenticatorAssertionResponseValidationSucceededEvent(
                credential, options, record, result
            )
        )
        return result


def _refuse_another_record(
    record: CredentialRecordInterface,
    credential: PublicKeyCredential,
    options: PublicKeyCredentialRequestOptions,
) -> None:
    """Refuse ``record`` unless it holds the credential posted, made for the options' RP.

    The caller looks the record up by the id posted; a lookup that found
    another — by a prefix, a case-folding column, a digest collision — or a
    record made for another relying party would have the response checked
    against a key it does not belong to. Both are compared in constant time,
    so the comparison says nothing of the stored values.

    Raises:
        AuthenticatorResponseVerificationError: When the credential ids
            differ, or the record's relying party is not the options' — or
            either names none.
    """
    if not hmac.compare_digest(record.get_credential_id(), credential.raw_id):
        raise AuthenticatorResponseVerificationError(
            "The record holds another credential id than the one posted."
        )
    rp_id, expected = record.get_rp_id(), options.rp_id
    if (
        rp_id is None
        or expected is None
        or not hmac.compare_digest(rp_id.encode(), expected.encode())
    ):
        raise AuthenticatorResponseVerificationError(
            "The record was made for another relying party than the options name."
        )

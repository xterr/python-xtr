"""A registration's response checked by every step, and the record it makes."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final

from xtr_clock import SystemClock
from xtr_logging_contracts import EXCEPTION_KEY, NullLogger

from xtr_security_webauthn._masked import masked
from xtr_security_webauthn.event import (
    AuthenticatorAttestationResponseValidationFailedEvent,
    AuthenticatorAttestationResponseValidationSucceededEvent,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.exception.webauthn_error import WebauthnError
from xtr_security_webauthn.model.credential_record import CredentialRecord

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
    from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
        CeremonyStepManagerFactory,
    )
    from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_creation_options import (
        PublicKeyCredentialCreationOptions,
    )

__all__ = ["AuthenticatorAttestationResponseValidator"]


@final
class AuthenticatorAttestationResponseValidator:
    """Checks a registration's response through every step, and makes the record of it.

    Pure: it stores nothing — whoever registers the passkey stores the record,
    and refuses an id already registered. The ceremony runs off the event loop,
    since an attestation's certificate chain is checked in it. Success and
    refusal are announced; a refusal is also logged, the credential id masked,
    and raised as it was.
    """

    __slots__ = ("_ceremony", "_clock", "_credential_record_class", "_event_dispatcher", "_logger")

    def __init__(
        self,
        ceremony_step_manager_factory: CeremonyStepManagerFactory,
        event_dispatcher: EventDispatcherInterface,
        *,
        credential_record_class: type[AbstractCredentialRecord] = CredentialRecord,
        logger: LoggerInterface | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Check registrations through the factory's registration ceremony.

        Args:
            ceremony_step_manager_factory: Builds the ceremony, over the
                configured origins, formats and trust anchors.
            event_dispatcher: Where success and refusal are announced.
            credential_record_class: The class a record is made as.
            logger: Where a refusal is logged. Defaults to nowhere.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._ceremony = ceremony_step_manager_factory.creation_ceremony()
        self._event_dispatcher: EventDispatcherInterface = event_dispatcher
        self._credential_record_class: type[AbstractCredentialRecord] = credential_record_class
        self._logger: LoggerInterface = logger if logger is not None else NullLogger()
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def check(
        self, credential: PublicKeyCredential, options: PublicKeyCredentialCreationOptions
    ) -> AbstractCredentialRecord:
        """Check ``credential`` against ``options``; return the record made of it.

        Raises:
            AuthenticatorResponseVerificationError: When a step refuses it.
            UnsupportedFeatureError: When it uses something not accepted.
        """
        try:
            context = await asyncio.to_thread(self._ceremony.check, credential, options)
            record = self._record(context, options)
        except WebauthnError as error:
            self._logger.notice(
                "A passkey registration was refused.",
                {"credential_id": masked(credential.raw_id), EXCEPTION_KEY: error},
            )
            _ = await self._event_dispatcher.dispatch(
                AuthenticatorAttestationResponseValidationFailedEvent(credential, options, error)
            )
            raise
        _ = await self._event_dispatcher.dispatch(
            AuthenticatorAttestationResponseValidationSucceededEvent(credential, options, record)
        )
        return record

    def _record(
        self, context: CeremonyContext, options: PublicKeyCredentialCreationOptions
    ) -> AbstractCredentialRecord:
        """Return the record of what the ceremony proved."""
        data = context.authenticator_data
        attested = data.attested_credential_data
        attestation_object = context.attestation_object
        attestation_type = context.attestation_type
        if attested is None or attestation_object is None or attestation_type is None:
            raise AuthenticatorResponseVerificationError("The ceremony verified no attestation.")
        return self._credential_record_class(
            attested.credential_id,
            options.user.id,
            attested.public_key,
            created_at=self._clock.now(),
            sign_count=data.sign_count,
            transports=context.attestation_response().transports,
            aaguid=attested.aaguid,
            attestation_format=attestation_object.fmt,
            attestation_type=attestation_type,
            attestation_trusted=context.attestation_trusted,
            trust_path=context.trust_path,
            backup_eligible=data.backup_eligible,
            backup_state=data.backup_state,
            uv_initialized=data.user_verified,
            discoverable=context.discoverable,
            rp_id=options.rp.id,
        )

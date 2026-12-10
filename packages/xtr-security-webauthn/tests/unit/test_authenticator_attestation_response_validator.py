"""A registration's response checked by every step, and the record it makes."""

from __future__ import annotations

import datetime
import threading
from typing import TYPE_CHECKING
from uuid import UUID

import pytest
from xtr_clock import MockClock
from xtr_logging_contracts import Level

from tests.support.announcements import Announcements
from tests.support.ceremonies import CHALLENGE, RP_ID, USER_HANDLE, creation_options
from tests.support.certificates import CertificateAuthority
from tests.support.recording_logger import RecordingLogger
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.attestation_statement.attestation_statement_support_manager import (
    AttestationStatementSupportManager,
)
from xtr_security_webauthn.attestation_statement.none_attestation_statement_support import (
    NoneAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.event import (
    AuthenticatorAttestationResponseValidationFailedEvent,
    AuthenticatorAttestationResponseValidationSucceededEvent,
)
from xtr_security_webauthn.exception import (
    AuthenticatorResponseVerificationError,
    UnsupportedFeatureError,
)
from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions

_NOW = datetime.datetime(2026, 3, 1, tzinfo=datetime.UTC)
_EVENTS = (
    AuthenticatorAttestationResponseValidationSucceededEvent,
    AuthenticatorAttestationResponseValidationFailedEvent,
)


class _AppRecord(AbstractCredentialRecord):
    pass


class _ThreadRecorder:
    def __init__(self) -> None:
        self.threads: list[int] = []

    def check(
        self,
        inputs: AuthenticationExtensions,
        client_outputs: AuthenticationExtensions,
        authenticator_outputs: Mapping[str, object] | None,
    ) -> None:
        del inputs, client_outputs, authenticator_outputs
        self.threads.append(threading.get_ident())


def _validator(
    announcements: Announcements, factory: CeremonyStepManagerFactory | None = None
) -> AuthenticatorAttestationResponseValidator:
    return AuthenticatorAttestationResponseValidator(
        factory if factory is not None else CeremonyStepManagerFactory(clock=MockClock(_NOW)),
        announcements.dispatcher,
        clock=MockClock(_NOW),
    )


@pytest.mark.anyio
async def test_a_registration_makes_the_record_of_everything_it_proved() -> None:
    authority = CertificateAuthority.mint()
    authenticator = VirtualAuthenticator(certificate_authority=authority, aaguid=bytes(range(16)))
    document, credential = authenticator.create(
        CHALLENGE,
        USER_HANDLE,
        attestation="basic",
        flags=Flags(backup_eligible=True, backup_state=True),
        sign_count=4,
    )
    factory = CeremonyStepManagerFactory(trust_anchors=(authority.root,), clock=MockClock(_NOW))

    record = await _validator(Announcements(), factory).check(
        PublicKeyCredential.from_json(document), creation_options()
    )

    assert record.get_credential_id() == credential.credential_id
    assert record.get_user_handle() == USER_HANDLE
    assert record.get_public_key() == credential.public_key
    assert record.get_sign_count() == 4
    assert record.get_transports() == (
        AuthenticatorTransport.INTERNAL,
        AuthenticatorTransport.HYBRID,
    )
    assert record.get_aaguid() == UUID(bytes=bytes(range(16)))
    assert record.get_attestation_format() == "packed"
    assert record.get_attestation_type() is AttestationType.BASIC
    assert record.is_attestation_trusted()
    assert len(record.get_trust_path()) == 1
    assert record.is_backup_eligible()
    assert record.is_backed_up()
    assert record.is_uv_initialized()
    assert record.is_discoverable() is True
    assert record.get_rp_id() == RP_ID
    assert record.get_label() == ""
    assert record.get_created_at() == _NOW
    assert record.get_last_used_at() is None
    assert record.get_usage_count() == 0
    assert record.get_last_challenge_digest() is None


@pytest.mark.anyio
async def test_an_unverified_registration_without_cred_props_records_as_much() -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, flags=Flags(user_verified=False), resident_key=None
    )

    record = await _validator(Announcements()).check(
        PublicKeyCredential.from_json(document), creation_options()
    )

    assert not record.is_uv_initialized()
    assert record.is_discoverable() is None
    assert record.get_attestation_type() is AttestationType.NONE
    assert not record.is_attestation_trusted()


@pytest.mark.anyio
async def test_the_record_is_made_of_the_class_configured() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    validator = AuthenticatorAttestationResponseValidator(
        CeremonyStepManagerFactory(),
        Announcements().dispatcher,
        credential_record_class=_AppRecord,
    )

    record = await validator.check(PublicKeyCredential.from_json(document), creation_options())

    assert type(record) is _AppRecord


@pytest.mark.anyio
async def test_a_registration_that_passes_is_announced_with_its_record() -> None:
    announcements = Announcements(*_EVENTS)
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    credential = PublicKeyCredential.from_json(document)
    options = creation_options()

    record = await _validator(announcements).check(credential, options)

    (event,) = announcements.events
    assert isinstance(event, AuthenticatorAttestationResponseValidationSucceededEvent)
    assert event.get_record() is record
    assert event.get_credential() is credential
    assert event.get_options() is options


@pytest.mark.anyio
async def test_a_refused_registration_is_announced_logged_masked_and_raised() -> None:
    announcements = Announcements(*_EVENTS)
    logger = RecordingLogger()
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, origin="https://evil.test")
    credential = PublicKeyCredential.from_json(document)
    validator = AuthenticatorAttestationResponseValidator(
        CeremonyStepManagerFactory(), announcements.dispatcher, logger=logger
    )

    with pytest.raises(AuthenticatorResponseVerificationError) as raised:
        _ = await validator.check(credential, creation_options())

    (event,) = announcements.events
    assert isinstance(event, AuthenticatorAttestationResponseValidationFailedEvent)
    assert event.get_error() is raised.value
    ((level, _, context),) = logger.records
    assert level is Level.NOTICE
    assert context["credential_id"] == f"{credential.id[:6]}...(32 bytes)"
    assert credential.id not in str(context)


@pytest.mark.anyio
async def test_a_format_not_accepted_is_refused_and_announced() -> None:
    announcements = Announcements(*_EVENTS)
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, attestation="self")
    factory = CeremonyStepManagerFactory(
        attestation_statement_supports=AttestationStatementSupportManager(
            [NoneAttestationStatementSupport()]
        )
    )

    with pytest.raises(UnsupportedFeatureError):
        _ = await _validator(announcements, factory).check(
            PublicKeyCredential.from_json(document), creation_options()
        )

    assert announcements.kinds() == [AuthenticatorAttestationResponseValidationFailedEvent]


@pytest.mark.anyio
async def test_the_ceremony_runs_off_the_event_loop() -> None:
    recorder = _ThreadRecorder()
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    factory = CeremonyStepManagerFactory(extension_output_checkers=(recorder,))

    _ = await _validator(Announcements(), factory).check(
        PublicKeyCredential.from_json(document), creation_options()
    )

    assert recorder.threads
    assert recorder.threads[0] != threading.get_ident()

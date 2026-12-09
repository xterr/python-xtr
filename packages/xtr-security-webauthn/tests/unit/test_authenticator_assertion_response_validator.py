"""A sign-in's response checked by every step, and what it proved."""

from __future__ import annotations

import pytest
from xtr_logging_contracts import Level

from tests.support.announcements import Announcements
from tests.support.ceremonies import (
    CHALLENGE,
    CREATED_AT,
    RP_ID,
    USER_HANDLE,
    record_of,
    request_options,
)
from tests.support.recording_logger import RecordingLogger
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.authenticator_assertion_response_validator import (
    AuthenticatorAssertionResponseValidator,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.event import (
    AuthenticatorAssertionResponseValidationFailedEvent,
    AuthenticatorAssertionResponseValidationSucceededEvent,
    BackupStatusChangedEvent,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError, CounterError
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

_EVENTS = (
    AuthenticatorAssertionResponseValidationSucceededEvent,
    AuthenticatorAssertionResponseValidationFailedEvent,
    BackupStatusChangedEvent,
)


def _validator(
    announcements: Announcements, logger: RecordingLogger | None = None
) -> AuthenticatorAssertionResponseValidator:
    return AuthenticatorAssertionResponseValidator(
        CeremonyStepManagerFactory(), announcements.dispatcher, logger=logger
    )


@pytest.mark.anyio
async def test_a_sign_in_answers_what_its_assertion_proved() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, sign_count=7)

    result = await _validator(Announcements()).check(
        record_of(credential, sign_count=3),
        PublicKeyCredential.from_json(document),
        request_options(),
        user_handle=None,
    )

    assert result.credential_id == credential.credential_id
    assert result.user_handle == USER_HANDLE
    assert result.sign_count == 7
    assert result.user_present
    assert result.user_verified
    assert not result.backup_eligible
    assert not result.backup_state
    assert result.uv_initialized


@pytest.mark.anyio
async def test_user_verification_once_initialised_stays_so() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = CredentialRecord(
        credential.credential_id,
        USER_HANDLE,
        credential.public_key,
        created_at=CREATED_AT,
        uv_initialized=True,
        rp_id=RP_ID,
    )
    document = authenticator.get(credential, CHALLENGE, flags=Flags(user_verified=False))

    result = await _validator(Announcements()).check(
        record, PublicKeyCredential.from_json(document), request_options(), user_handle=USER_HANDLE
    )

    assert not result.user_verified
    assert result.uv_initialized


@pytest.mark.anyio
async def test_a_sign_in_that_passes_is_announced_with_its_result() -> None:
    announcements = Announcements(*_EVENTS)
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = record_of(credential)
    assertion = PublicKeyCredential.from_json(authenticator.get(credential, CHALLENGE))

    result = await _validator(announcements).check(
        record, assertion, request_options(), user_handle=None
    )

    (event,) = announcements.events
    assert isinstance(event, AuthenticatorAssertionResponseValidationSucceededEvent)
    assert event.get_result() is result
    assert event.get_record() is record
    assert event.get_credential() is assertion


@pytest.mark.anyio
async def test_a_passkey_that_became_synced_is_announced_before_the_success() -> None:
    announcements = Announcements(*_EVENTS)
    authenticator = VirtualAuthenticator(counting=False)
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = record_of(credential, backup_eligible=True)
    document = authenticator.get(
        credential, CHALLENGE, flags=Flags(backup_eligible=True, backup_state=True)
    )

    result = await _validator(announcements).check(
        record, PublicKeyCredential.from_json(document), request_options(), user_handle=None
    )

    assert announcements.kinds() == [
        BackupStatusChangedEvent,
        AuthenticatorAssertionResponseValidationSucceededEvent,
    ]
    changed = announcements.events[0]
    assert isinstance(changed, BackupStatusChangedEvent)
    assert changed.get_record() is record
    assert (changed.get_previous(), changed.get_current()) == (False, True)
    assert result.backup_state


@pytest.mark.anyio
async def test_a_refused_sign_in_is_announced_logged_masked_and_raised() -> None:
    announcements = Announcements(*_EVENTS)
    logger = RecordingLogger()
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    assertion = PublicKeyCredential.from_json(
        authenticator.get(credential, CHALLENGE, signature=b"\x30\x00")
    )

    with pytest.raises(AuthenticatorResponseVerificationError) as raised:
        _ = await _validator(announcements, logger).check(
            record_of(credential), assertion, request_options(), user_handle=None
        )

    (event,) = announcements.events
    assert isinstance(event, AuthenticatorAssertionResponseValidationFailedEvent)
    assert event.get_error() is raised.value
    ((level, _, context),) = logger.records
    assert level is Level.NOTICE
    assert context["credential_id"] == f"{assertion.id[:6]}...(32 bytes)"
    assert assertion.id not in str(context)


@pytest.mark.anyio
async def test_a_counter_that_did_not_rise_is_refused_and_announced() -> None:
    announcements = Announcements(*_EVENTS)
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, sign_count=2)

    with pytest.raises(CounterError):
        _ = await _validator(announcements).check(
            record_of(credential, sign_count=5),
            PublicKeyCredential.from_json(document),
            request_options(),
            user_handle=None,
        )

    assert announcements.kinds() == [AuthenticatorAssertionResponseValidationFailedEvent]


@pytest.mark.anyio
async def test_a_record_of_another_credential_id_is_refused_and_announced() -> None:
    announcements = Announcements(*_EVENTS)
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = CredentialRecord(
        b"\x09" * 32, USER_HANDLE, credential.public_key, created_at=CREATED_AT, rp_id=RP_ID
    )
    assertion = PublicKeyCredential.from_json(authenticator.get(credential, CHALLENGE))

    with pytest.raises(AuthenticatorResponseVerificationError, match="credential id"):
        _ = await _validator(announcements).check(
            record, assertion, request_options(), user_handle=None
        )

    assert announcements.kinds() == [AuthenticatorAssertionResponseValidationFailedEvent]


@pytest.mark.anyio
@pytest.mark.parametrize("rp_id", ["other.example", None], ids=["another", "none"])
async def test_a_record_made_for_another_relying_party_is_refused_and_announced(
    rp_id: str | None,
) -> None:
    announcements = Announcements(*_EVENTS)
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = CredentialRecord(
        credential.credential_id,
        USER_HANDLE,
        credential.public_key,
        created_at=CREATED_AT,
        rp_id=rp_id,
    )
    assertion = PublicKeyCredential.from_json(authenticator.get(credential, CHALLENGE))

    with pytest.raises(AuthenticatorResponseVerificationError, match="relying party"):
        _ = await _validator(announcements).check(
            record, assertion, request_options(), user_handle=None
        )

    assert announcements.kinds() == [AuthenticatorAssertionResponseValidationFailedEvent]


@pytest.mark.anyio
async def test_options_naming_no_relying_party_are_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    assertion = PublicKeyCredential.from_json(authenticator.get(credential, CHALLENGE))

    with pytest.raises(AuthenticatorResponseVerificationError, match="relying party"):
        _ = await _validator(Announcements()).check(
            record_of(credential), assertion, request_options(rp_id=None), user_handle=None
        )

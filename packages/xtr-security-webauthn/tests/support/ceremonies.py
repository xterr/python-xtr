"""Ceremonies for step tests: options, records and contexts over the virtual authenticator.

Each step test makes a response with the virtual authenticator, reads it into
a context the way the ceremony does — through a manager running no step — and
hands that context to the one step it checks.
"""

from __future__ import annotations

import datetime
from dataclasses import replace
from typing import TYPE_CHECKING, Final

from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.ceremony_step.ceremony_step_manager import CeremonyStepManager
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

if TYPE_CHECKING:
    from tests.support.virtual_authenticator import VirtualCredential
    from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
    from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential_descriptor import (
        PublicKeyCredentialDescriptor,
    )

__all__ = [
    "CHALLENGE",
    "CREATED_AT",
    "RP_ID",
    "USER_HANDLE",
    "creation_context",
    "creation_options",
    "record_of",
    "request_context",
    "request_options",
]

RP_ID: Final = "testserver"
CHALLENGE: Final = bytes(range(32))
USER_HANDLE: Final = b"\x07" * 32
CREATED_AT: Final = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)


def creation_options(
    *,
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED,
    algorithms: tuple[int, ...] = (-8, -7, -257),
    extensions: AuthenticationExtensions | None = None,
    rp_id: str = RP_ID,
) -> PublicKeyCredentialCreationOptions:
    """Return creation options for the test relying party and user, as a profile makes them."""
    options = PublicKeyCredentialCreationOptions(
        rp=PublicKeyCredentialRpEntity(id=rp_id, name="Test"),
        user=PublicKeyCredentialUserEntity(id=USER_HANDLE, name="alice", display_name="Alice"),
        challenge=CHALLENGE,
        pub_key_cred_params=tuple(PublicKeyCredentialParameters(alg=alg) for alg in algorithms),
        authenticator_selection=AuthenticatorSelectionCriteria(user_verification=user_verification),
    )
    return options if extensions is None else replace(options, extensions=extensions)


def request_options(
    *,
    allow_credentials: tuple[PublicKeyCredentialDescriptor, ...] = (),
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED,
    rp_id: str | None = RP_ID,
) -> PublicKeyCredentialRequestOptions:
    """Return request options for the test relying party, as a profile makes them."""
    return PublicKeyCredentialRequestOptions(
        challenge=CHALLENGE,
        rp_id=rp_id,
        allow_credentials=allow_credentials,
        user_verification=user_verification,
    )


def record_of(
    credential: VirtualCredential,
    *,
    sign_count: int = 0,
    backup_eligible: bool = False,
    user_handle: bytes | None = None,
) -> CredentialRecord:
    """Return the record a registration of ``credential`` stored."""
    return CredentialRecord(
        credential.credential_id,
        user_handle if user_handle is not None else credential.user_handle,
        credential.public_key,
        created_at=CREATED_AT,
        sign_count=sign_count,
        backup_eligible=backup_eligible,
        rp_id=RP_ID,
    )


def creation_context(
    document: dict[str, object],
    options: PublicKeyCredentialCreationOptions | None = None,
    *,
    allowed_origins: tuple[str, ...] = (),
    allow_subdomains: bool = False,
) -> CeremonyContext:
    """Return the context a registration posting ``document`` is checked in."""
    manager = CeremonyStepManager(
        (), allowed_origins=allowed_origins, allow_subdomains=allow_subdomains
    )
    return manager.check(
        PublicKeyCredential.from_json(document),
        options if options is not None else creation_options(),
    )


def request_context(
    document: dict[str, object],
    record: CredentialRecordInterface,
    options: PublicKeyCredentialRequestOptions | None = None,
    *,
    user_handle: bytes | None = None,
    allowed_origins: tuple[str, ...] = (),
) -> CeremonyContext:
    """Return the context a sign-in posting ``document`` is checked in against ``record``."""
    manager = CeremonyStepManager((), allowed_origins=allowed_origins)
    return manager.check(
        PublicKeyCredential.from_json(document),
        options if options is not None else request_options(),
        record=record,
        user_handle=user_handle,
    )

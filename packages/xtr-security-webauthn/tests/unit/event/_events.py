"""What the event tests announce: a credential, options, a record, a result, an error."""

from __future__ import annotations

import datetime

from xtr_security_webauthn.assertion_result import AssertionResult
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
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

__all__ = ["CREATION", "CREDENTIAL", "ERROR", "RECORD", "REQUEST", "RESULT"]

CREDENTIAL = PublicKeyCredential(
    raw_id=b"\x01" * 16,
    response=AuthenticatorAssertionResponse(
        client_data_json=b"{}", authenticator_data=b"\x00", signature=b"\x30"
    ),
)
CREATION = PublicKeyCredentialCreationOptions(
    rp=PublicKeyCredentialRpEntity(id="testserver", name="Test"),
    user=PublicKeyCredentialUserEntity(id=b"\x02" * 32, name="alice", display_name="Alice"),
    challenge=bytes(32),
    pub_key_cred_params=(PublicKeyCredentialParameters(alg=-7),),
)
REQUEST = PublicKeyCredentialRequestOptions(challenge=bytes(32))
RECORD = CredentialRecord(
    b"\x01" * 16,
    b"\x02" * 32,
    b"\xa0",
    created_at=datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC),
)
RESULT = AssertionResult(
    credential_id=b"\x01" * 16,
    user_handle=b"\x02" * 32,
    sign_count=1,
    user_present=True,
    user_verified=True,
    backup_eligible=False,
    backup_state=False,
    uv_initialized=True,
)
ERROR = AuthenticatorResponseVerificationError("The signature does not verify.")

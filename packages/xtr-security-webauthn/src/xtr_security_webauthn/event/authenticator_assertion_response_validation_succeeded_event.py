"""A sign-in's response that passed every step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_event_dispatcher_contracts import Event

if TYPE_CHECKING:
    from xtr_security_webauthn.assertion_result import AssertionResult
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

__all__ = ["AuthenticatorAssertionResponseValidationSucceededEvent"]


@final
@dataclass(frozen=True, slots=True)
class AuthenticatorAssertionResponseValidationSucceededEvent(Event):
    """Announces that a sign-in's response passed every step, and what it proved.

    The record is as it was before the sign-in: whoever signs the user in
    stores what the result says.

    Attributes:
        credential: The credential the browser posted.
        options: The options the sign-in was started with.
        record: The record the response was checked against.
        result: What the assertion proved.
    """

    credential: PublicKeyCredential
    options: PublicKeyCredentialRequestOptions
    record: CredentialRecordInterface
    result: AssertionResult

    def get_credential(self) -> PublicKeyCredential:
        """Return the credential the browser posted."""
        return self.credential

    def get_options(self) -> PublicKeyCredentialRequestOptions:
        """Return the options the sign-in was started with."""
        return self.options

    def get_record(self) -> CredentialRecordInterface:
        """Return the record the response was checked against."""
        return self.record

    def get_result(self) -> AssertionResult:
        """Return what the assertion proved."""
        return self.result

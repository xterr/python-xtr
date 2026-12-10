"""A ceremony's steps, run in order over the response read once."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn._fido2 import (
    read_attestation_object,
    read_authenticator_data,
    read_client_data,
)
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)

from .ceremony_context import CeremonyContext

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.public_key_credential_request_options import (
        PublicKeyCredentialRequestOptions,
    )

    from .ceremony_step_interface import CeremonyStepInterface

__all__ = ["CeremonyStepManager"]


@final
class CeremonyStepManager:
    """Runs one ceremony's steps, in order, over the response the browser sent.

    The response is read once, into a :class:`CeremonyContext` carrying the
    configured origins, before the first step runs; a response of the wrong
    kind for the options — an assertion answering a registration — is refused
    before any step.
    """

    __slots__ = ("_allow_subdomains", "_allowed_origins", "_steps")

    def __init__(
        self,
        steps: Sequence[CeremonyStepInterface],
        *,
        allowed_origins: Sequence[str] = (),
        allow_subdomains: bool = False,
    ) -> None:
        """Run ``steps``, in order, against the configured origins."""
        self._steps: tuple[CeremonyStepInterface, ...] = tuple(steps)
        self._allowed_origins: tuple[str, ...] = tuple(allowed_origins)
        self._allow_subdomains: bool = allow_subdomains

    @property
    def steps(self) -> tuple[CeremonyStepInterface, ...]:
        """The steps, in the order they run."""
        return self._steps

    def check(
        self,
        credential: PublicKeyCredential,
        options: PublicKeyCredentialCreationOptions | PublicKeyCredentialRequestOptions,
        *,
        record: CredentialRecordInterface | None = None,
        user_handle: bytes | None = None,
    ) -> CeremonyContext:
        """Run every step over ``credential``, answering ``options``; return what they found.

        Args:
            credential: The credential the browser posted.
            options: The options the ceremony was started with.
            record: The stored record a sign-in is checked against.
            user_handle: The handle of the user a username-first sign-in was
                started for.

        Raises:
            AuthenticatorResponseVerificationError: When the response does not
                read, is of the wrong kind, or a step refuses it.
            UnsupportedFeatureError: When a registration uses something the
                package does not accept.
        """
        response = credential.response
        client_data = read_client_data(response.client_data_json)
        if isinstance(options, PublicKeyCredentialCreationOptions):
            if not isinstance(response, AuthenticatorAttestationResponse):
                raise AuthenticatorResponseVerificationError(
                    "A registration is answered with an attestation."
                )
            attestation_object = read_attestation_object(response.attestation_object)
            authenticator_data = attestation_object.authenticator_data
        else:
            if not isinstance(response, AuthenticatorAssertionResponse):
                raise AuthenticatorResponseVerificationError(
                    "A sign-in is answered with an assertion."
                )
            attestation_object = None
            authenticator_data = read_authenticator_data(response.authenticator_data)
        context = CeremonyContext(
            credential=credential,
            options=options,
            client_data=client_data,
            authenticator_data=authenticator_data,
            allowed_origins=self._allowed_origins,
            allow_subdomains=self._allow_subdomains,
            record=record,
            user_handle=user_handle,
            attestation_object=attestation_object,
        )
        for step in self._steps:
            step.process(context)
        return context

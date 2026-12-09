"""Step 3 of a passkey sign-in: the same three operations before any answer about the id."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, final

from xtr_security_core.exception import BadCredentialsError

from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._dummy_key import dummy_public_key
from xtr_security_webauthn._masked import masked
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.ceremony_step.check_credential_id import MAX_CREDENTIAL_ID_LENGTH
from xtr_security_webauthn.exception.unknown_credential_error import UnknownCredentialError
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_security_core.exception import AuthenticationError

    from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
        AssertionSignatureVerifier,
    )
    from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
        FakeCredentialGeneratorInterface,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.options_storage.options_item import OptionsItem
    from xtr_security_webauthn.public_key_credential import PublicKeyCredential
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

__all__ = ["AssertionLookup"]


@final
class AssertionLookup:
    """Finds the record and the user an assertion names, after the same work for every id.

    Every id posted — a real one, one the store lacks, a decoy — costs, in
    this order and once each, one lookup of a record by the id, one lookup of
    a user by a handle (the record's, or the placeholder no user carries) and
    one signature check (against the record's key, or a key no signature
    verifies against). Only then is the answer given, so how long a refusal
    takes says nothing about which refusal it is, and no rejected id reaches
    the user provider.

    An id longer than WebAuthn lets any credential be is refused before any of
    that: no registration stores one, and its length is all the refusal tells.

    The stores are reached through locators: one left unconfigured refuses
    when it is first asked, naming its setting, never when a request's
    services are built.
    """

    __slots__ = (
        "_credential_records",
        "_fake_credentials",
        "_signature_verifier",
        "_user_entities",
    )

    def __init__(
        self,
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        user_entities: ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        fake_credentials: ServiceLocator[FakeCredentialGeneratorInterface],
        signature_verifier: AssertionSignatureVerifier,
    ) -> None:
        """Look ids up through the stores, and check signatures through ``signature_verifier``.

        Args:
            credential_records: Where the passkeys are kept.
            user_entities: Where the users they sign in are kept.
            fake_credentials: What tells a decoy from an id never issued.
            signature_verifier: The one check of an assertion's signature,
                the ceremony's own.
        """
        self._credential_records = credential_records
        self._user_entities = user_entities
        self._fake_credentials = fake_credentials
        self._signature_verifier = signature_verifier

    async def find(
        self,
        credential: PublicKeyCredential,
        item: OptionsItem,
        *,
        realm: str,
        signal_unknown_credentials: bool,
    ) -> tuple[CredentialRecordInterface, UserEntityInterface]:
        """Return the record ``credential`` names and the user of ``realm`` it signs in.

        Raises:
            UnknownCredentialError: When the store lacks the id, it is no
                decoy, signalling is on and the options allowed any passkey
                — the authenticator offered one it holds, which the page may
                tell it to forget.
            BadCredentialsError: For every other refusal: an id the store
                lacks or no credential could have, a user missing or of
                another realm, a signature that does not verify.
        """
        response = credential.response
        if not isinstance(response, AuthenticatorAssertionResponse):
            raise BadCredentialsError("The credential posted carries no assertion.")
        if len(credential.raw_id) > MAX_CREDENTIAL_ID_LENGTH:
            raise BadCredentialsError(
                f"A credential id has {MAX_CREDENTIAL_ID_LENGTH} bytes at most; "
                f"{masked(credential.raw_id)} has more."
            )
        records = await self._credential_records.get(None)
        entities = await self._user_entities.get(None)
        record = await records.find_one_by_credential_id(credential.raw_id)
        user_entity = await entities.find_one_by_user_handle(
            PLACEHOLDER_USER_HANDLE if record is None else record.get_user_handle()
        )
        verified = self._signature_verifier.verify(
            dummy_public_key() if record is None else record.get_public_key(),
            response.authenticator_data + hashlib.sha256(response.client_data_json).digest(),
            response.signature,
        )
        shown = masked(credential.raw_id)
        if record is None:
            raise await self._unknown(credential, item, shown, signal=signal_unknown_credentials)
        if user_entity is None or user_entity.get_realm() != realm:
            raise BadCredentialsError(
                f"The passkey {shown} signs in no user of the realm {realm!r}."
            )
        if not verified:
            raise BadCredentialsError(f"The signature of the passkey {shown} does not verify.")
        return record, user_entity

    async def _unknown(
        self, credential: PublicKeyCredential, item: OptionsItem, shown: str, *, signal: bool
    ) -> AuthenticationError:
        """Return the refusal of an id the store lacks: named only where the page may signal it.

        A decoy is never named, against any options: the server tells it from
        an id never issued by the id alone, and naming it would tell a decoy
        from a real passkey.
        """
        options = item.options
        named = (
            signal
            and isinstance(options, PublicKeyCredentialRequestOptions)
            and not options.allow_credentials
            and not (await self._fake_credentials.get(None)).is_fake(credential.raw_id)
        )
        if named:
            return UnknownCredentialError(
                base64url(credential.raw_id), f"No passkey is held for {shown}."
            )
        return BadCredentialsError(f"No passkey is held for {shown}.")

"""Step 3 of a passkey sign-in: the same three operations before any answer about the id.

The work is counted, never timed: a recording repository and verifier log every
lookup and check, and each refusal of an id is shown to make exactly one record
lookup, one handle lookup and one signature check, in that order.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_security_core.exception import BadCredentialsError

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_options
from tests.support.locators import OneServiceLocator
from tests.support.records import a_user_entity
from tests.support.virtual_authenticator import VirtualAuthenticator, VirtualCredential
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._dummy_key import dummy_public_key
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.authenticator._assertion_lookup import AssertionLookup
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.exception import UnknownCredentialError
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor

if TYPE_CHECKING:
    from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
        FakeCredentialGeneratorInterface,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

pytestmark = pytest.mark.anyio

_EQUAL_WORK = ["record", "handle", "signature"]

type Found = tuple[CredentialRecordInterface, UserEntityInterface]


@final
class _Work:
    """A store, a decoy generator and a verifier at once, logging every lookup and check."""

    def __init__(
        self,
        record: CredentialRecordInterface | None,
        user_entity: UserEntityInterface | None,
        *,
        verifies: bool = True,
        decoy: bool = False,
    ) -> None:
        self.record = record
        self.user_entity = user_entity
        self.verifies = verifies
        self.decoy = decoy
        self.calls: list[str] = []
        self.handles: list[bytes] = []
        self.keys: list[bytes] = []
        self.signed: list[bytes] = []

    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        del credential_id
        self.calls.append("record")
        return self.record

    async def find_one_by_user_handle(self, user_handle: bytes) -> UserEntityInterface | None:
        self.calls.append("handle")
        self.handles.append(user_handle)
        return self.user_entity

    def verify(self, public_key: bytes, signed_data: bytes, signature: bytes) -> bool:
        del signature
        self.calls.append("signature")
        self.keys.append(public_key)
        self.signed.append(signed_data)
        return self.verifies

    def is_fake(self, credential_id: bytes) -> bool:
        del credential_id
        return self.decoy

    def lookup(self, verifier: AssertionSignatureVerifier | None = None) -> AssertionLookup:
        records = cast("CredentialRecordRepositoryInterface", cast("object", self))
        entities = cast("PublicKeyCredentialUserEntityRepositoryInterface", cast("object", self))
        fakes = cast("FakeCredentialGeneratorInterface", cast("object", self))
        recording = cast("AssertionSignatureVerifier", cast("object", self))
        return AssertionLookup(
            OneServiceLocator(records).as_locator(),
            OneServiceLocator(entities).as_locator(),
            OneServiceLocator(fakes).as_locator(),
            verifier if verifier is not None else recording,
        )


def _signed_in(signature: bytes | None = None) -> tuple[PublicKeyCredential, VirtualCredential]:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, signature=signature)
    return PublicKeyCredential.from_json(document), credential


def _item(*, username_first: bool = False) -> OptionsItem:
    allowed = (PublicKeyCredentialDescriptor(id=b"\x05" * 16),) if username_first else ()
    return OptionsItem.issue(
        request_options(allow_credentials=allowed),
        "firewall:main:login",
        issued_at=a_user_entity().get_created_at(),
    )


async def _find(
    lookup: AssertionLookup,
    posted: PublicKeyCredential,
    *,
    item: OptionsItem | None = None,
    signal: bool = True,
) -> Found:
    return await lookup.find(
        posted,
        item if item is not None else _item(),
        realm="default",
        signal_unknown_credentials=signal,
    )


def _owner() -> UserEntityInterface:
    return a_user_entity(user_handle=USER_HANDLE)


async def test_a_real_id_signed_well_in_the_realm_finds_its_record_and_user() -> None:
    posted, credential = _signed_in()
    record, entity = record_of(credential), _owner()
    work = _Work(record, entity)

    found = await _find(work.lookup(), posted)

    assert found == (record, entity)
    assert work.calls == _EQUAL_WORK
    assert work.handles == [USER_HANDLE]
    assert work.keys == [credential.public_key]


async def test_the_signature_is_checked_over_the_raw_bytes_posted() -> None:
    posted, credential = _signed_in()
    work = _Work(record_of(credential), _owner())
    response = posted.response
    assert isinstance(response, AuthenticatorAssertionResponse)

    _ = await _find(work.lookup(), posted)

    digest = hashlib.sha256(response.client_data_json).digest()
    assert work.signed == [response.authenticator_data + digest]


async def test_an_id_longer_than_any_passkey_holds_is_refused_before_any_lookup() -> None:
    posted, credential = _signed_in()
    work = _Work(record_of(credential), _owner())

    with pytest.raises(BadCredentialsError) as refused:
        _ = await _find(work.lookup(), replace(posted, raw_id=b"\x01" * 1024))

    assert not isinstance(refused.value, UnknownCredentialError)
    assert work.calls == []


async def test_an_id_of_the_longest_length_a_passkey_holds_is_looked_up() -> None:
    posted, credential = _signed_in()
    work = _Work(record_of(credential), _owner())

    _ = await _find(work.lookup(), replace(posted, raw_id=b"\x01" * 1023))

    assert work.calls == _EQUAL_WORK


async def test_a_decoy_gets_the_generic_answer_after_the_same_work() -> None:
    posted, _ = _signed_in()
    work = _Work(None, None, verifies=False, decoy=True)

    with pytest.raises(BadCredentialsError) as refused:
        _ = await _find(work.lookup(), posted)

    assert not isinstance(refused.value, UnknownCredentialError)
    assert work.calls == _EQUAL_WORK
    assert work.handles == [PLACEHOLDER_USER_HANDLE]
    assert work.keys == [dummy_public_key()]


async def test_an_unknown_id_in_a_usernameless_sign_in_is_named_after_the_same_work() -> None:
    posted, _ = _signed_in()
    work = _Work(None, None, verifies=False)

    with pytest.raises(UnknownCredentialError) as refused:
        _ = await _find(work.lookup(), posted)

    assert refused.value.credential_id == base64url(posted.raw_id)
    assert work.calls == _EQUAL_WORK


async def test_an_unknown_id_is_not_named_with_signalling_off() -> None:
    posted, _ = _signed_in()

    with pytest.raises(BadCredentialsError) as refused:
        _ = await _find(_Work(None, None, verifies=False).lookup(), posted, signal=False)

    assert not isinstance(refused.value, UnknownCredentialError)


async def test_an_unknown_id_in_a_username_first_sign_in_is_not_named() -> None:
    posted, _ = _signed_in()
    lookup = _Work(None, None, verifies=False).lookup()

    with pytest.raises(BadCredentialsError) as refused:
        _ = await _find(lookup, posted, item=_item(username_first=True))

    assert not isinstance(refused.value, UnknownCredentialError)


async def test_a_passkey_of_another_realm_gets_the_generic_answer_after_the_same_work() -> None:
    posted, credential = _signed_in()
    other_realm = a_user_entity(user_handle=USER_HANDLE, realm="admin")
    work = _Work(record_of(credential), other_realm)

    with pytest.raises(BadCredentialsError) as refused:
        _ = await _find(work.lookup(), posted)

    assert not isinstance(refused.value, UnknownCredentialError)
    assert work.calls == _EQUAL_WORK


async def test_a_passkey_whose_user_is_gone_gets_the_generic_answer_after_the_same_work() -> None:
    posted, credential = _signed_in()
    work = _Work(record_of(credential), None)

    with pytest.raises(BadCredentialsError):
        _ = await _find(work.lookup(), posted)

    assert work.calls == _EQUAL_WORK


async def test_a_real_id_signed_badly_gets_the_generic_answer_after_the_same_work() -> None:
    posted, credential = _signed_in()
    work = _Work(record_of(credential), _owner(), verifies=False)

    with pytest.raises(BadCredentialsError, match="signature"):
        _ = await _find(work.lookup(), posted)

    assert work.calls == _EQUAL_WORK


async def test_garbage_signature_bytes_get_the_generic_answer_never_an_error() -> None:
    posted, credential = _signed_in(b"\x00\xff")
    lookup = _Work(record_of(credential), _owner()).lookup(AssertionSignatureVerifier())

    with pytest.raises(BadCredentialsError, match="signature"):
        _ = await _find(lookup, posted)

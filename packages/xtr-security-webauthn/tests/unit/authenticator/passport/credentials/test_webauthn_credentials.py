"""The passkey a sign-in posted, the options it answers and the record it names."""

from __future__ import annotations

from xtr_security_http.authenticator.passport.credentials.credentials_interface import (
    CredentialsInterface,
)

from tests.support.ceremonies import CHALLENGE, request_options
from tests.support.records import a_credential_record, a_user_entity
from xtr_security_webauthn.authenticator.passport.credentials.webauthn_credentials import (
    WebauthnCredentials,
)
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor

_POSTED = PublicKeyCredential.from_json(
    {
        "id": "AQID",
        "rawId": "AQID",
        "type": "public-key",
        "response": {"clientDataJSON": "eyJ9", "authenticatorData": "AAEC", "signature": "MEU"},
    }
)


def _credentials() -> WebauthnCredentials:
    issued_at = a_credential_record().get_created_at()
    item = OptionsItem.issue(request_options(), "firewall:main:login", issued_at=issued_at)
    return WebauthnCredentials(_POSTED, item, a_credential_record(), a_user_entity())


def test_it_carries_what_the_sign_in_posted_and_found() -> None:
    credentials = _credentials()

    assert credentials.get_credential() is _POSTED
    assert credentials.get_options_item().options.challenge == CHALLENGE
    assert credentials.get_record().get_credential_id() == a_credential_record().get_credential_id()
    assert credentials.get_user_entity().get_user_identifier() == "ada"


def test_it_starts_unresolved_and_is_resolved_once_the_ceremony_passed() -> None:
    credentials = _credentials()
    assert not credentials.is_resolved()

    credentials.mark_resolved()

    assert credentials.is_resolved()


def test_it_is_a_credential() -> None:
    assert isinstance(_credentials(), CredentialsInterface)


def test_its_text_form_shows_no_credential_id_whole() -> None:
    shown = repr(_credentials())

    descriptor = PublicKeyCredentialDescriptor(id=a_credential_record().get_credential_id())
    assert str(descriptor.to_json()["id"]) not in shown

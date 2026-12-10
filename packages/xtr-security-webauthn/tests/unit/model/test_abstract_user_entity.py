"""The stored user entity every class of one starts from."""

from __future__ import annotations

import datetime

import pytest

from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity

_CREATED_AT = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)
_HANDLE = bytes(range(32))


def _entity(user_handle: bytes = _HANDLE) -> AbstractUserEntity:
    return AbstractUserEntity(
        user_handle, "admin", "ada@example.com", display_name="Ada", created_at=_CREATED_AT
    )


def test_every_value_it_is_given_is_kept() -> None:
    entity = _entity()

    assert entity.get_user_handle() == bytes(range(32))
    assert entity.get_realm() == "admin"
    assert entity.get_user_identifier() == "ada@example.com"
    assert entity.get_display_name() == "Ada"
    assert entity.get_created_at() == _CREATED_AT


def test_the_placeholder_handle_is_refused() -> None:
    with pytest.raises(InvalidDataError, match="placeholder"):
        _ = _entity(PLACEHOLDER_USER_HANDLE)


def test_it_is_told_to_the_browser_by_its_handle_identifier_and_display_name() -> None:
    assert _entity().to_public_key_credential_user_entity() == PublicKeyCredentialUserEntity(
        id=bytes(range(32)), name="ada@example.com", display_name="Ada"
    )


def test_its_text_form_shows_the_realm_and_the_handle_masked_never_the_user() -> None:
    shown = repr(_entity())

    assert "admin" in shown
    assert "AAECAw...(32 bytes)" in shown
    assert "ada@example.com" not in shown
    assert "Ada" not in shown

"""The entity a signed-in user registers a passkey under: theirs, or a new one."""

from __future__ import annotations

import pytest
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.named_users import NamedUser
from tests.support.records import HANDLE, a_user_entity
from tests.support.usernamed_users import UsernamedUser
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

pytestmark = pytest.mark.anyio


def _guesser(
    entities: in_memory.PublicKeyCredentialUserEntityRepository,
) -> CurrentUserEntityGuesser:
    return CurrentUserEntityGuesser(entities, UserEntityGenerator())


async def test_the_entity_the_user_holds_in_the_realm_is_found() -> None:
    entities = in_memory.PublicKeyCredentialUserEntityRepository()
    held = a_user_entity("ada@example.com")
    assert await entities.save_user_entity(held)

    found = await _guesser(entities).find_user_entity("default", InMemoryUser("ada@example.com"))

    assert found is held


async def test_a_user_holding_none_gets_one_made_and_left_unsaved() -> None:
    entities = in_memory.PublicKeyCredentialUserEntityRepository()

    made = await _guesser(entities).find_user_entity("admin", InMemoryUser("bob@example.com"))

    assert (made.get_realm(), made.get_user_identifier()) == ("admin", "bob@example.com")
    assert made.get_display_name() == "bob@example.com"
    assert len(made.get_user_handle()) == 32
    assert await entities.find_one_by_user_identifier("admin", "bob@example.com") is None


async def test_an_entity_of_another_realm_is_not_the_users_here() -> None:
    entities = in_memory.PublicKeyCredentialUserEntityRepository()
    assert await entities.save_user_entity(a_user_entity("ada@example.com"))

    made = await _guesser(entities).find_user_entity("admin", InMemoryUser("ada@example.com"))

    assert made.get_realm() == "admin"
    assert made.get_user_handle() != HANDLE


def test_the_browser_is_told_the_users_names_as_they_are_now() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())
    entity = a_user_entity("old@example.com", display_name="Old")

    told = guesser.public_key_credential_user_entity(entity, InMemoryUser("new@example.com"))

    assert told == PublicKeyCredentialUserEntity(
        id=HANDLE, name="new@example.com", display_name="new@example.com"
    )


async def test_a_user_naming_itself_is_made_an_entity_under_that_name() -> None:
    entities = in_memory.PublicKeyCredentialUserEntityRepository()

    made = await _guesser(entities).find_user_entity("default", NamedUser("ada", "Ada Lovelace"))

    assert made.get_user_identifier() == "ada"
    assert made.get_display_name() == "Ada Lovelace"


def test_a_user_naming_itself_is_shown_under_that_name_as_it_is_now() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())
    entity = a_user_entity("ada", display_name="Old")

    told = guesser.public_key_credential_user_entity(entity, NamedUser("ada", "Ada Lovelace"))

    assert told == PublicKeyCredentialUserEntity(id=HANDLE, name="ada", display_name="Ada Lovelace")


async def test_a_user_naming_itself_with_nothing_is_shown_as_its_identifier() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())

    made = await guesser.find_user_entity("default", NamedUser("ada", "  "))
    told = guesser.public_key_credential_user_entity(made, NamedUser("ada", ""))

    assert made.get_display_name() == "ada"
    assert told.display_name == "ada"


def test_a_user_giving_a_username_is_told_to_the_browser_under_it() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())

    told = guesser.public_key_credential_user_entity(
        a_user_entity("u-1"), UsernamedUser("u-1", "ada@example.com")
    )

    assert told.name == "ada@example.com"


def test_a_users_username_is_trimmed() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())

    told = guesser.public_key_credential_user_entity(
        a_user_entity("u-1"), UsernamedUser("u-1", "  ada  ")
    )

    assert told.name == "ada"


def test_a_user_giving_a_blank_username_is_told_under_its_identifier() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())

    told = guesser.public_key_credential_user_entity(
        a_user_entity("u-1"), UsernamedUser("u-1", " ")
    )

    assert told.name == "u-1"


def test_a_users_username_leaves_its_display_name_to_the_identifier() -> None:
    guesser = _guesser(in_memory.PublicKeyCredentialUserEntityRepository())

    told = guesser.public_key_credential_user_entity(
        a_user_entity("u-1"), UsernamedUser("u-1", "ada")
    )

    assert told.display_name == "u-1"


async def test_a_users_username_is_not_the_display_name_its_new_entity_is_made_under() -> None:
    entities = in_memory.PublicKeyCredentialUserEntityRepository()

    made = await _guesser(entities).find_user_entity("default", UsernamedUser("u-1", "ada"))

    assert made.get_display_name() == "u-1"

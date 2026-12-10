"""The entity of a user registering a first passkey, its handle 32 random bytes."""

from __future__ import annotations

import datetime

from xtr_clock import MockClock

from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

_NOW = datetime.datetime(2026, 3, 1, tzinfo=datetime.UTC)


class _AppUserEntity(AbstractUserEntity):
    pass


def test_the_entity_is_of_the_user_and_realm_asked_made_now() -> None:
    entity = UserEntityGenerator(clock=MockClock(_NOW)).generate("admin", "ada", "Ada Lovelace")

    assert type(entity) is UserEntity
    assert entity.get_realm() == "admin"
    assert entity.get_user_identifier() == "ada"
    assert entity.get_display_name() == "Ada Lovelace"
    assert entity.get_created_at() == _NOW


def test_the_handle_is_thirty_two_bytes_never_twice_the_same() -> None:
    generator = UserEntityGenerator()

    handles = {generator.generate("default", "ada", "Ada").get_user_handle() for _ in range(8)}

    assert len(handles) == 8
    assert {len(handle) for handle in handles} == {32}


def test_the_entity_is_made_of_the_class_configured() -> None:
    entity = UserEntityGenerator(user_entity_class=_AppUserEntity).generate("default", "ada", "Ada")

    assert type(entity) is _AppUserEntity

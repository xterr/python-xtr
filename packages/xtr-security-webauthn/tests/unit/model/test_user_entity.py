"""The stored user entity a deployment gets when it asks for nothing more."""

from __future__ import annotations

import datetime

from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.model.user_entity import UserEntity


def test_it_is_the_abstract_entity_a_deployment_extends() -> None:
    assert issubclass(UserEntity, AbstractUserEntity)


def test_it_is_built_as_the_abstract_entity_is() -> None:
    created_at = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)

    entity = UserEntity(b"\x02" * 32, "default", "ada", display_name="Ada", created_at=created_at)

    assert entity.get_created_at() == created_at

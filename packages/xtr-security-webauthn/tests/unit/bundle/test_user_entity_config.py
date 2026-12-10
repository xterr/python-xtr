"""Which class a deployment's user entities are."""

from __future__ import annotations

from typing import cast

import pytest

from xtr_security_webauthn.bundle.user_entity_config import UserEntityConfig
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.model.user_entity import UserEntity


class _AppUserEntity(AbstractUserEntity):
    pass


def test_the_shipped_entity_is_the_default() -> None:
    assert UserEntityConfig().classname is UserEntity


def test_a_class_of_the_applications_own_is_kept() -> None:
    assert UserEntityConfig(classname=_AppUserEntity).classname is _AppUserEntity


@pytest.mark.parametrize("configured", [object, "UserEntity"])
def test_anything_but_an_entity_class_is_refused_naming_the_setting(configured: object) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"user_entity\.classname"):
        _ = UserEntityConfig(classname=cast("type[AbstractUserEntity]", configured))

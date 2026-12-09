"""Building the repositories that keep passkeys and their users in a database."""

from __future__ import annotations

from typing import cast

from xtr_dependency_injection import ScopeFactoryInterface

from tests.support.app_models import AppCredentialRecord, AppUserEntity
from xtr_security_webauthn.bundle._persistence_factories import (
    credential_record_repository_factory,
    user_entity_repository_factory,
)
from xtr_security_webauthn.repository import orm

_SCOPE_FACTORY = cast("ScopeFactoryInterface", object())


def test_the_passkeys_store_is_built_on_the_connection_and_class_named() -> None:
    factory = credential_record_repository_factory("passkeys", AppCredentialRecord)

    built = factory(_SCOPE_FACTORY)

    assert factory.__annotations__ == {
        "scope_factory": ScopeFactoryInterface,
        "return": orm.CredentialRecordRepository,
    }
    assert built._scope_factory is _SCOPE_FACTORY
    assert built._connection == "passkeys"
    assert built._record_class is AppCredentialRecord


def test_the_users_store_is_built_on_the_connection_and_class_named() -> None:
    factory = user_entity_repository_factory("passkeys", AppUserEntity)

    built = factory(_SCOPE_FACTORY)

    assert factory.__annotations__ == {
        "scope_factory": ScopeFactoryInterface,
        "return": orm.PublicKeyCredentialUserEntityRepository,
    }
    assert built._scope_factory is _SCOPE_FACTORY
    assert built._connection == "passkeys"
    assert built._entity_class is AppUserEntity

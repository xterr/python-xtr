"""What stands in for the stores when a deployment has named none."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn, cast

import pytest

from xtr_security_webauthn.bundle._no_persistence import (
    UNCONFIGURED_STORES,
    refuse_an_unnamed_store,
    refuse_without_persistence,
    refusing_store_factory,
    unconfigured_store_factories,
)
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import FunctionType


def _built(factory: Callable[..., object]) -> object:
    """Call ``factory`` as the container would."""
    return factory()


def test_every_store_a_persistence_supplies_stands_in() -> None:
    assert list(UNCONFIGURED_STORES) == [
        CredentialRecordRepositoryInterface,
        PublicKeyCredentialUserEntityRepositoryInterface,
        CredentialsRevokerInterface,
    ]


def test_each_stand_in_is_keyed_by_the_interface_it_fills() -> None:
    returned = [
        cast("type", factory.__annotations__["return"])
        for factory in unconfigured_store_factories()
    ]

    assert returned == list(UNCONFIGURED_STORES)


def test_each_stand_in_is_named_after_the_interface_it_fills() -> None:
    names = [cast("FunctionType", factory).__name__ for factory in unconfigured_store_factories()]

    assert names == [f"webauthn_unconfigured_{store.__name__}" for store in UNCONFIGURED_STORES]


@pytest.mark.parametrize("index", range(len(UNCONFIGURED_STORES)))
def test_each_stand_in_refuses_naming_the_setting(index: int) -> None:
    factory = unconfigured_store_factories()[index]

    with pytest.raises(InvalidConfigurationError, match='"persistence" is not configured'):
        _ = _built(factory)


def test_a_stand_in_refuses_through_the_refusal_it_was_given() -> None:
    def refusal() -> NoReturn:
        raise InvalidConfigurationError("named elsewhere")

    factory = refusing_store_factory(CredentialRecordRepositoryInterface, refusal)

    with pytest.raises(InvalidConfigurationError, match="named elsewhere"):
        _ = _built(factory)


def test_the_refusal_names_the_file_and_the_persistences_to_choose_from() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_without_persistence()

    message = str(refused.value)
    assert "config/packages/webauthn.py" in message
    assert "InMemoryPersistenceConfig()" in message
    assert "OrmPersistenceConfig()" in message
    assert "CustomPersistenceConfig(...)" in message


def test_a_store_an_applications_persistence_left_unnamed_refuses_naming_its_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"persistence\.user_entity_repository"'):
        refuse_an_unnamed_store("persistence.user_entity_repository")

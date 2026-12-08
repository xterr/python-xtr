"""What stands in for the stores when a deployment has named no persistence."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn, cast

import pytest

from xtr_security_two_factor.bundle._kept_factors import KeptFactors
from xtr_security_two_factor.bundle._no_persistence import (
    UNCONFIGURED_STORES,
    refuse_without_persistence,
    refusing_store_factory,
    unconfigured_store_factories,
)
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import FunctionType


def _built(factory: Callable[..., object]) -> object:
    """Call ``factory`` as the container would."""
    return factory()


def test_every_store_a_persistence_supplies_stands_in() -> None:
    assert set(UNCONFIGURED_STORES) == {
        TotpCredentialRepositoryInterface,
        BackupCodeRepositoryInterface,
        TrustedDeviceRepositoryInterface,
        EmailCredentialRepositoryInterface,
        EmailAuthCodeRepositoryInterface,
        CredentialsRevokerInterface,
    }


def test_each_stand_in_is_keyed_by_the_interface_it_fills() -> None:
    returned = [
        cast("type", factory.__annotations__["return"])
        for factory in unconfigured_store_factories(KeptFactors())
    ]

    assert returned == list(UNCONFIGURED_STORES)


def test_a_factor_the_deployment_does_not_keep_has_no_stand_in() -> None:
    kept = KeptFactors(totp_credentials=False, backup_codes=False, email=False)

    returned = [
        cast("type", factory.__annotations__["return"])
        for factory in unconfigured_store_factories(kept)
    ]

    assert returned == [TrustedDeviceRepositoryInterface, CredentialsRevokerInterface]


def test_each_stand_in_is_named_after_the_interface_it_fills() -> None:
    names = [
        cast("FunctionType", factory).__name__
        for factory in unconfigured_store_factories(KeptFactors())
    ]

    assert names == [f"two_factor_unconfigured_{store.__name__}" for store in UNCONFIGURED_STORES]


@pytest.mark.parametrize("index", range(len(UNCONFIGURED_STORES)))
def test_each_stand_in_refuses_naming_the_setting(index: int) -> None:
    factory = unconfigured_store_factories(KeptFactors())[index]

    with pytest.raises(InvalidConfigurationError, match='"persistence" is not configured'):
        _ = _built(factory)


def test_a_stand_in_refuses_through_the_refusal_it_was_given() -> None:
    def refusal() -> NoReturn:
        raise InvalidConfigurationError("named elsewhere")

    factory = refusing_store_factory(TotpCredentialRepositoryInterface, refusal)

    with pytest.raises(InvalidConfigurationError, match="named elsewhere"):
        _ = _built(factory)


def test_the_refusal_names_the_file_and_the_persistences_to_choose_from() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_without_persistence()

    message = str(refused.value)
    assert "config/packages/two_factor.py" in message
    assert "InMemoryPersistenceConfig()" in message
    assert "OrmPersistenceConfig()" in message
    assert "CustomPersistenceConfig(...)" in message

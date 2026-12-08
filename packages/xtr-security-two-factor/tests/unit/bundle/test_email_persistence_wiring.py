"""Registering the stores of the codes sent by email, where a deployment keeps them."""

from __future__ import annotations

from typing import final

from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.bundle._email_persistence_wiring import (
    register_email_stores_in_database,
    register_email_stores_in_memory,
)
from xtr_security_two_factor.bundle.email_auth_code_config import EmailAuthCodeConfig
from xtr_security_two_factor.bundle.email_credential_config import EmailCredentialConfig
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig
from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository as InMemoryEmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository as InMemoryEmailCredentialRepository,
)
from xtr_security_two_factor.repository.orm import (
    EmailAuthCodeRepository as StoredEmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.orm import (
    EmailCredentialRepository as StoredEmailCredentialRepository,
)


@final
class _OwnEmailCredential(AbstractEmailCredential):
    """An application's own address class."""


@final
class _OwnEmailAuthCode(AbstractEmailAuthCode):
    """An application's own emailed-code class."""


def test_in_this_process_both_email_interfaces_reach_a_store() -> None:
    services = RecordingConfigurator()

    register_email_stores_in_memory(services.as_configurator())

    assert services.aliases == {
        (EmailCredentialRepositoryInterface, None): (InMemoryEmailCredentialRepository, None),
        (EmailAuthCodeRepositoryInterface, None): (InMemoryEmailAuthCodeRepository, None),
    }
    assert [definition.service_type for definition in services.definitions] == [
        InMemoryEmailCredentialRepository,
        InMemoryEmailAuthCodeRepository,
    ]


def test_in_a_database_both_email_interfaces_reach_a_stored_repository() -> None:
    services = RecordingConfigurator()

    _ = register_email_stores_in_database(TwoFactorConfig(), "reports", services.as_configurator())

    assert services.aliases == {
        (EmailCredentialRepositoryInterface, None): (StoredEmailCredentialRepository, None),
        (EmailAuthCodeRepositoryInterface, None): (StoredEmailAuthCodeRepository, None),
    }
    assert len(services.definitions) == 2


def test_in_a_database_the_configured_classes_are_the_ones_mapped() -> None:
    config = TwoFactorConfig(
        email_credential=EmailCredentialConfig(classname=_OwnEmailCredential),
        email_auth_code=EmailAuthCodeConfig(classname=_OwnEmailAuthCode),
    )

    mapped = register_email_stores_in_database(
        config,
        "reports",
        RecordingConfigurator().as_configurator(),
    )

    assert mapped == (_OwnEmailCredential, _OwnEmailAuthCode)

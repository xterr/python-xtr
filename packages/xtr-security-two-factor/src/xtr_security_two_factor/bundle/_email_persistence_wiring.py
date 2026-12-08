"""Registering the stores of the codes sent by email, where a deployment keeps them.

Codes by email keep two stores — the addresses codes are sent to, and the codes
sent — registered together or not at all: neither is any use without the
other. The rest of the persistence wiring calls in here once it knows the
deployment keeps codes by email, and wires every other store itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator

    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_email_stores_in_database", "register_email_stores_in_memory"]


def register_email_stores_in_memory(services: ServiceConfigurator) -> None:
    """Keep the addresses and the codes sent to them in this process, forgotten when it ends."""
    _ = services.set(InMemoryEmailCredentialRepository)
    services.alias(EmailCredentialRepositoryInterface, InMemoryEmailCredentialRepository)
    _ = services.set(InMemoryEmailAuthCodeRepository)
    services.alias(EmailAuthCodeRepositoryInterface, InMemoryEmailAuthCodeRepository)


def register_email_stores_in_database(
    config: TwoFactorConfig,
    connection: str,
    services: ServiceConfigurator,
) -> tuple[type[AbstractEmailCredential], type[AbstractEmailAuthCode]]:
    """Keep the addresses and the codes sent to them in ``connection``'s tables.

    The stored repositories are imported only here, called only where the
    factors are kept in a database and the orm bundle is active: elsewhere
    the extra they need may not be installed.

    Returns:
        The class an address is and the class a code sent is, as configured:
        the classes their tables are mapped from.
    """
    from xtr_security_two_factor.repository.orm import (  # noqa: PLC0415 -- imported only where the factors are kept in a database
        EmailAuthCodeRepository,
        EmailCredentialRepository,
    )

    from ._persistence_factories import (  # noqa: PLC0415 -- imported only where the factors are kept in a database
        email_auth_code_repository_factory,
        email_credential_repository_factory,
    )

    email_credential_class = config.email_credential.classname
    email_auth_code_class = config.email_auth_code.classname
    _ = services.set(email_credential_repository_factory(connection, email_credential_class))
    services.alias(EmailCredentialRepositoryInterface, EmailCredentialRepository)
    _ = services.set(email_auth_code_repository_factory(connection, email_auth_code_class))
    services.alias(EmailAuthCodeRepositoryInterface, EmailAuthCodeRepository)
    return email_credential_class, email_auth_code_class

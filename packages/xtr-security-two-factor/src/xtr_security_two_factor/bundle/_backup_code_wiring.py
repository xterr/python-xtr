"""Registering backup codes, when the deployment offers them.

Nothing here is registered unless ``backup_codes.enabled``: the manager issuing
and spending the codes, and the hasher they are kept under — a hasher of the
step's own, under the qualifier :data:`HASHER_QUALIFIER`, rather than whatever an
application hashes its users' passwords with. The codes' repository is the
persistence's; the listener accepting a code is each firewall's own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final

from xtr_clock import ClockInterface
from xtr_dependency_injection import Target, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_password_hasher import PasswordHasherInterface, create_auto_password_hasher

from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["HASHER_QUALIFIER", "register_backup_codes"]

HASHER_QUALIFIER: Final = "two_factor"
"""The qualifier the hasher of the backup codes is registered under."""


def register_backup_codes(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the backup codes, when ``config`` switches them on."""
    if not config.backup_codes.enabled:
        return
    # Its own hasher: a backup code is machine-made, and an application changing
    # how it stores its users' passwords must not leave every issued code
    # unreadable.
    _ = services.set(_password_hasher(), qualifier=HASHER_QUALIFIER)
    _ = services.set(_backup_code_manager(config))
    services.alias(BackupCodeManagerInterface, BackupCodeManager)


def _password_hasher() -> Callable[[], PasswordHasherInterface]:
    """Return the factory of the hasher the codes are kept under: argon2id.

    The secure default of the hashing package, the older schemes still
    verifying behind it.
    """

    def two_factor_password_hasher() -> PasswordHasherInterface:
        return create_auto_password_hasher()

    return named_factory(two_factor_password_hasher, "two_factor_password_hasher")


def _backup_code_manager(config: TwoFactorConfig) -> Callable[..., BackupCodeManager]:
    """Return the factory of the manager, issuing sets of the configured size and class."""
    count = config.backup_codes.count
    code_class = config.backup_code.classname

    def two_factor_backup_code_manager(
        backup_code_repository: BackupCodeRepositoryInterface,
        password_hasher: PasswordHasherInterface,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
    ) -> BackupCodeManager:
        return BackupCodeManager(
            backup_code_repository,
            password_hasher,
            event_dispatcher,
            count=count,
            code_class=code_class,
            clock=clock,
        )

    two_factor_backup_code_manager.__annotations__ = {
        "backup_code_repository": BackupCodeRepositoryInterface,
        "password_hasher": Annotated[PasswordHasherInterface, Target(HASHER_QUALIFIER)],
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": BackupCodeManager,
    }
    return named_factory(two_factor_backup_code_manager, "two_factor_backup_code_manager")

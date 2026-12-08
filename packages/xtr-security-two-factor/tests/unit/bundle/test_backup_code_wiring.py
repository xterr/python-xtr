"""Registering backup codes, when the deployment offers them."""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception import ServiceNotFoundError
from xtr_password_hasher import MigratingPasswordHasher, PasswordHasherInterface

from tests.fixtures.bundle_settings.config import BACKUP_CODE_COUNT, BACKUP_CODES_ENV
from tests.support.sign_in import a_user
from xtr_security_two_factor import BackupCodeManager, BackupCodeManagerInterface
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._backup_code_wiring import HASHER_QUALIFIER

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.bundle_settings"


def _kernel(env: str) -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(_FIXTURE, env=env, debug=True, bundles={TwoFactorBundle: {"all": True}})


def test_the_hasher_is_the_steps_own() -> None:
    assert HASHER_QUALIFIER == "two_factor"


async def test_an_application_offering_no_backup_codes_has_no_manager() -> None:
    async with await _kernel("test").boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(BackupCodeManagerInterface)


async def test_an_application_offering_backup_codes_has_the_manager() -> None:
    async with await _kernel(BACKUP_CODES_ENV).boot() as booted:
        manager = await booted.container.get(BackupCodeManagerInterface)

    assert isinstance(manager, BackupCodeManager)
    assert repr(manager) == f"BackupCodeManager(count={BACKUP_CODE_COUNT})"


async def test_the_codes_are_hashed_with_argon2id() -> None:
    async with await _kernel(BACKUP_CODES_ENV).boot() as booted:
        hasher = await booted.container.get(PasswordHasherInterface, HASHER_QUALIFIER)
        manager = await booted.container.get(BackupCodeManagerInterface)
        codes = await manager.generate(a_user())
        known = await manager.is_backup_code(a_user(), codes[0])

    assert isinstance(hasher, MigratingPasswordHasher)
    assert hasher.hash("code").startswith("$argon2id$")
    assert known


async def test_an_application_offering_no_backup_codes_has_no_hasher_of_them() -> None:
    async with await _kernel("test").boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(PasswordHasherInterface, HASHER_QUALIFIER)

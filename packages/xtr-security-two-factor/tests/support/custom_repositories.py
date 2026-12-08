"""The stores an application keeping its users' second factors itself answers with.

What ``CustomPersistenceConfig`` is for: an application names services of its own
and the bundle registers no store at all. These stand in for them. Each one
delegates to the shipped in-process repository, so what the second step meets
is real behaviour — the contract suite runs them like any other — and what is
being proved is the wiring: that each interface reaches the class the
application named.

They are left open to subclassing on purpose: a fixture application registers
a subclass of each as a service, and another names *these* so that nothing
registers them, which is how the refusal is reached.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, override

# The container reads a registered store's constructor at runtime.
from xtr_clock import ClockInterface

from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository,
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
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_two_factor.model.backup_code_interface import BackupCodeInterface
    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface
    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface
    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = [
    "ApplicationBackupCodeStore",
    "ApplicationCredentialsRevoker",
    "ApplicationEmailAuthCodeStore",
    "ApplicationEmailCredentialStore",
    "ApplicationTotpCredentialStore",
    "ApplicationTrustedDeviceStore",
]


class ApplicationTotpCredentialStore(TotpCredentialRepositoryInterface):
    """The application's own store of authenticator-app enrolments."""

    _held: TotpCredentialRepository

    def __init__(self) -> None:
        self._held = TotpCredentialRepository()

    @override
    async def find(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        return await self._held.find(realm, user_identifier)

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> TotpCredentialInterface | None:
        return await self._held.find_pending(realm, user_identifier)

    @override
    async def save(self, credential: TotpCredentialInterface) -> None:
        await self._held.save(credential)

    @override
    async def remove(self, credential: TotpCredentialInterface) -> None:
        await self._held.remove(credential)

    @override
    async def claim_time_step(
        self,
        credential: TotpCredentialInterface,
        time_step: int,
        used_at: datetime,
    ) -> bool:
        return await self._held.claim_time_step(credential, time_step, used_at)


class ApplicationBackupCodeStore(BackupCodeRepositoryInterface):
    """The application's own store of backup codes."""

    _held: BackupCodeRepository

    def __init__(self) -> None:
        self._held = BackupCodeRepository()

    @override
    async def find_unused(self, realm: str, user_identifier: str) -> Sequence[BackupCodeInterface]:
        return await self._held.find_unused(realm, user_identifier)

    @override
    async def replace_all(
        self,
        realm: str,
        user_identifier: str,
        codes: Sequence[BackupCodeInterface],
    ) -> None:
        await self._held.replace_all(realm, user_identifier, codes)

    @override
    async def spend(self, code: BackupCodeInterface, used_at: datetime) -> bool:
        return await self._held.spend(code, used_at)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        await self._held.remove_all(realm, user_identifier)


class ApplicationTrustedDeviceStore(TrustedDeviceRepositoryInterface):
    """The application's own store of trusted browsers."""

    _held: TrustedDeviceRepository

    def __init__(self, clock: ClockInterface | None = None) -> None:
        self._held = TrustedDeviceRepository(clock)

    @override
    async def find(self, identifier: str) -> TrustedDeviceInterface | None:
        return await self._held.find(identifier)

    @override
    async def save(self, device: TrustedDeviceInterface) -> None:
        await self._held.save(device)

    @override
    async def remove(self, device: TrustedDeviceInterface) -> None:
        await self._held.remove(device)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        await self._held.remove_all(realm, user_identifier)

    @override
    async def rotate(
        self,
        device: TrustedDeviceInterface,
        expected_token_hash: str,
        token_hash: str,
        last_used_at: datetime,
    ) -> bool:
        return await self._held.rotate(device, expected_token_hash, token_hash, last_used_at)

    @override
    async def clear_expired(self) -> int:
        return await self._held.clear_expired()

    @override
    async def list(self, realm: str, user_identifier: str) -> Sequence[TrustedDeviceInterface]:
        return await self._held.list(realm, user_identifier)


class ApplicationEmailCredentialStore(EmailCredentialRepositoryInterface):
    """The application's own store of the email addresses codes are sent to."""

    _held: EmailCredentialRepository

    def __init__(self) -> None:
        self._held = EmailCredentialRepository()

    @override
    async def find(self, realm: str, user_identifier: str) -> EmailCredentialInterface | None:
        return await self._held.find(realm, user_identifier)

    @override
    async def find_pending(
        self,
        realm: str,
        user_identifier: str,
    ) -> EmailCredentialInterface | None:
        return await self._held.find_pending(realm, user_identifier)

    @override
    async def save(self, credential: EmailCredentialInterface) -> None:
        await self._held.save(credential)

    @override
    async def confirm(self, pending: EmailCredentialInterface, confirmed_at: datetime) -> bool:
        return await self._held.confirm(pending, confirmed_at)

    @override
    async def mark_used(self, credential: EmailCredentialInterface, used_at: datetime) -> None:
        await self._held.mark_used(credential, used_at)

    @override
    async def remove(self, credential: EmailCredentialInterface) -> None:
        await self._held.remove(credential)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        await self._held.remove_all(realm, user_identifier)


class ApplicationEmailAuthCodeStore(EmailAuthCodeRepositoryInterface):
    """The application's own store of the codes sent by email."""

    _held: EmailAuthCodeRepository

    def __init__(self) -> None:
        self._held = EmailAuthCodeRepository()

    @override
    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        return await self._held.find_active(realm, user_identifier, purpose, now)

    @override
    async def find_last(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
    ) -> EmailAuthCodeInterface | None:
        return await self._held.find_last(realm, user_identifier, purpose)

    @override
    async def issue(self, code: EmailAuthCodeInterface) -> None:
        await self._held.issue(code)

    @override
    async def spend(self, code: EmailAuthCodeInterface, used_at: datetime) -> bool:
        return await self._held.spend(code, used_at)

    @override
    async def record_failure(
        self,
        code: EmailAuthCodeInterface,
        max_attempts: int,
        failed_at: datetime,
    ) -> int:
        return await self._held.record_failure(code, max_attempts, failed_at)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        await self._held.remove_all(realm, user_identifier)

    @override
    async def clear_expired(self, now: datetime) -> int:
        return await self._held.clear_expired(now)


class ApplicationCredentialsRevoker(CredentialsRevokerInterface):
    """What the application forgets a user's factors through.

    It records whom it was asked about rather than forgetting anything: the
    stores it would reach are the application's, and what a test needs to see
    is that the bundle asked *this* one.
    """

    revoked: list[tuple[str, str]]

    def __init__(self) -> None:
        self.revoked = []

    @override
    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        self.revoked.append((realm, user_identifier))

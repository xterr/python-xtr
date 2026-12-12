"""Forgetting every second factor a user holds, through the repositories that keep them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.custom_repositories import (
    ApplicationBackupCodeStore,
    ApplicationEmailAuthCodeStore,
    ApplicationEmailCredentialStore,
    ApplicationTotpCredentialStore,
    ApplicationTrustedDeviceStore,
)
from tests.support.models import (
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
    an_email_auth_code,
    an_email_credential,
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
from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker

if TYPE_CHECKING:
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface

pytestmark = pytest.mark.anyio


@final
class _Stores:
    """The in-process repositories, holding the factors of ada, and of bob beside her."""

    def __init__(self) -> None:
        self.totp_credentials = TotpCredentialRepository()
        self.backup_codes = BackupCodeRepository()
        self.trusted_devices = TrustedDeviceRepository(MockClock(NOW))
        self.email_credentials = EmailCredentialRepository()
        self.email_auth_codes = EmailAuthCodeRepository()
        self.announcements = Announcements(FactorChangedEvent)

    async def enrol(self, user_identifier: str, realm: str = "default") -> None:
        await self.totp_credentials.save(
            a_totp_credential(f"totp-{user_identifier}", realm, user_identifier, confirmed_at=NOW),
        )
        await self.backup_codes.replace_all(
            realm,
            user_identifier,
            [a_backup_code(f"code-{user_identifier}", realm, user_identifier)],
        )
        await self.trusted_devices.save(
            a_trusted_device(f"device-{user_identifier}", realm, user_identifier),
        )
        await self.email_credentials.save(
            an_email_credential(
                f"email-{user_identifier}",
                realm,
                user_identifier,
                confirmed_at=NOW,
            ),
        )
        await self.email_auth_codes.issue(
            an_email_auth_code(f"emailed-{user_identifier}", realm, user_identifier),
        )

    async def held_by(self, user_identifier: str, realm: str = "default") -> tuple[bool, ...]:
        return (
            await self.totp_credentials.find(realm, user_identifier) is not None,
            bool(await self.backup_codes.find_unused(realm, user_identifier)),
            bool(await self.trusted_devices.list(realm, user_identifier)),
            await self.email_credentials.find(realm, user_identifier) is not None,
            await self.email_auth_codes.find_last(realm, user_identifier, "sign_in") is not None,
        )

    def revoker(self) -> CredentialsRevoker:
        return CredentialsRevoker(
            self.announcements.dispatcher,
            totp_credential_repository=self.totp_credentials,
            backup_code_repository=self.backup_codes,
            trusted_device_repository=self.trusted_devices,
            email_credential_repository=self.email_credentials,
            email_auth_code_repository=self.email_auth_codes,
        )


@final
class _RecordingTotpCredentials(ApplicationTotpCredentialStore):
    """Writes down, in a list shared with the others, when it forgot an enrolment."""

    def __init__(self, forgotten: list[str]) -> None:
        super().__init__()
        self.forgotten = forgotten

    @override
    async def remove(self, credential: TotpCredentialInterface) -> None:
        self.forgotten.append("totp")
        await super().remove(credential)


@final
class _RecordingBackupCodes(ApplicationBackupCodeStore):
    """Writes down, in a list shared with the others, when it forgot a user's codes."""

    def __init__(self, forgotten: list[str]) -> None:
        super().__init__()
        self.forgotten = forgotten

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        self.forgotten.append("backup")
        await super().remove_all(realm, user_identifier)


@final
class _RecordingTrustedDevices(ApplicationTrustedDeviceStore):
    """Writes down, in a list shared with the others, when it forgot a user's browsers."""

    def __init__(self, forgotten: list[str]) -> None:
        super().__init__(MockClock(NOW))
        self.forgotten = forgotten

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        self.forgotten.append("device")
        await super().remove_all(realm, user_identifier)


@final
class _RecordingEmailCredentials(ApplicationEmailCredentialStore):
    """Writes down, in a list shared with the others, when it forgot a user's addresses."""

    def __init__(self, forgotten: list[str]) -> None:
        super().__init__()
        self.forgotten = forgotten

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        self.forgotten.append("email")
        await super().remove_all(realm, user_identifier)


@final
class _RecordingEmailAuthCodes(ApplicationEmailAuthCodeStore):
    """Writes down, in a list shared with the others, when it forgot a user's emailed codes."""

    def __init__(self, forgotten: list[str]) -> None:
        super().__init__()
        self.forgotten = forgotten

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        self.forgotten.append("emailed")
        await super().remove_all(realm, user_identifier)


async def test_every_factor_of_the_user_is_forgotten() -> None:
    stores = _Stores()
    await stores.enrol("ada")

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert await stores.held_by("ada") == (False, False, False, False, False)


async def test_another_users_factors_are_left_alone() -> None:
    stores = _Stores()
    await stores.enrol("ada")
    await stores.enrol("bob")

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert await stores.held_by("bob") == (True, True, True, True, True)


async def test_the_users_factors_in_another_realm_are_left_alone() -> None:
    stores = _Stores()
    await stores.enrol("ada")
    await stores.enrol("ada", "admin")

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert await stores.held_by("ada", "admin") == (True, True, True, True, True)


async def test_a_user_holding_nothing_is_no_error() -> None:
    stores = _Stores()

    await stores.revoker().revoke_credentials_for_user("default", "nobody")

    assert await stores.held_by("nobody") == (False, False, False, False, False)


async def test_only_the_factors_kept_are_forgotten() -> None:
    stores = _Stores()
    await stores.enrol("ada")
    revoker = CredentialsRevoker(
        stores.announcements.dispatcher,
        totp_credential_repository=stores.totp_credentials,
    )

    await revoker.revoke_credentials_for_user("default", "ada")

    assert await stores.held_by("ada") == (False, True, True, True, True)
    assert stores.announcements.factor_changes() == [("ada", "default", "totp", "removed", None)]


async def test_a_revoker_keeping_nothing_forgets_nothing() -> None:
    stores = _Stores()
    await stores.enrol("ada")

    await CredentialsRevoker(stores.announcements.dispatcher).revoke_credentials_for_user(
        "default",
        "ada",
    )

    assert await stores.held_by("ada") == (True, True, True, True, True)
    assert stores.announcements.events == []


async def test_an_app_begun_beside_the_confirmed_one_is_forgotten_too() -> None:
    stores = _Stores()
    await stores.enrol("ada")
    await stores.totp_credentials.save(a_totp_credential("totp-ada-new"))

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert await stores.totp_credentials.find_pending("default", "ada") is None
    assert await stores.held_by("ada") == (False, False, False, False, False)


async def test_an_address_begun_beside_the_confirmed_one_is_forgotten_too() -> None:
    stores = _Stores()
    await stores.enrol("ada")
    await stores.email_credentials.save(an_email_credential("email-ada-new"))

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert await stores.email_credentials.find_pending("default", "ada") is None


async def test_the_trusted_browsers_go_first_and_the_codes_before_the_factors() -> None:
    forgotten: list[str] = []
    totp_credentials = _RecordingTotpCredentials(forgotten)
    await totp_credentials.save(a_totp_credential())
    revoker = CredentialsRevoker(
        EventDispatcher(),
        totp_credential_repository=totp_credentials,
        backup_code_repository=_RecordingBackupCodes(forgotten),
        trusted_device_repository=_RecordingTrustedDevices(forgotten),
        email_credential_repository=_RecordingEmailCredentials(forgotten),
        email_auth_code_repository=_RecordingEmailAuthCodes(forgotten),
    )

    await revoker.revoke_credentials_for_user("default", "ada")

    assert forgotten == ["device", "backup", "emailed", "totp", "email"]


async def test_each_kind_held_is_announced_removed_once_forgotten() -> None:
    stores = _Stores()
    await stores.enrol("ada", "staff")
    await stores.enrol("bob", "staff")

    await stores.revoker().revoke_credentials_for_user("staff", "ada")

    assert stores.announcements.factor_changes() == [
        ("ada", "staff", "trusted_device", "removed", None),
        ("ada", "staff", "backup_codes", "removed", None),
        ("ada", "staff", "totp", "removed", None),
        ("ada", "staff", "email", "removed", "ada@example.com"),
    ]


async def test_a_user_holding_nothing_hears_nothing() -> None:
    stores = _Stores()
    await stores.enrol("bob")

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert stores.announcements.events == []


async def test_only_what_was_begun_is_announced_with_no_address_to_tell() -> None:
    stores = _Stores()
    await stores.totp_credentials.save(a_totp_credential("totp-ada-new"))
    await stores.email_credentials.save(an_email_credential("email-ada-new"))

    await stores.revoker().revoke_credentials_for_user("default", "ada")

    assert stores.announcements.factor_changes() == [
        ("ada", "default", "totp", "removed", None),
        ("ada", "default", "email", "removed", None),
    ]

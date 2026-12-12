"""Forgetting every second factor a user holds, through the repositories that keep them."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from .credentials_revoker_interface import CredentialsRevokerInterface

if TYPE_CHECKING:
    from xtr_event_dispatcher_contracts import EventDispatcherInterface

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

__all__ = ["CredentialsRevoker"]


@final
class CredentialsRevoker(CredentialsRevokerInterface):
    """Forgets a user's trusted browsers, codes and factors, in that order, and announces each.

    Written against the repositories, so it works whatever keeps them — this
    process, a database, the application's own stores. It is handed the
    repositories of the factors a deployment keeps and forgets through those:
    a factor nobody keeps has nothing to forget.

    Not one transaction: each repository forgets its part on its own. The
    order is what keeps an interruption safe — the trusted browsers go first,
    since they are what lets a sign-in skip the second step, then the codes —
    backup codes, and the codes sent by email still live — and the factors
    last: the authenticator app, then the email addresses. Stopped halfway, a
    user is asked for a factor they still hold, never let past one they lost.

    What the user held is read before anything is forgotten, and once all of
    it is, each kind held is announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent` as removed: a user
    holding nothing hears nothing, and a user whose address is forgotten is
    told at that address, the last place they can be reached.
    """

    __slots__ = (
        "_backup_code_repository",
        "_email_auth_code_repository",
        "_email_credential_repository",
        "_event_dispatcher",
        "_totp_credential_repository",
        "_trusted_device_repository",
    )

    def __init__(  # noqa: PLR0913 -- the announcer, then one repository per factor a deployment may keep
        self,
        event_dispatcher: EventDispatcherInterface,
        *,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        trusted_device_repository: TrustedDeviceRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface | None = None,
    ) -> None:
        """Forget through the repositories of the factors the deployment keeps.

        Args:
            event_dispatcher: Where each kind of factor forgotten is
                announced.
            totp_credential_repository: Where the authenticator-app enrolments
                are kept, or ``None`` when the deployment keeps none.
            backup_code_repository: Where the backup codes are kept, or
                ``None`` when the deployment keeps none.
            trusted_device_repository: Where the trusted browsers are kept, or
                ``None`` when the deployment keeps none.
            email_credential_repository: Where the email addresses codes are
                sent to are kept, or ``None`` when the deployment sends none.
            email_auth_code_repository: Where the codes sent by email are
                kept, or ``None`` when the deployment sends none.
        """
        self._event_dispatcher = event_dispatcher
        self._totp_credential_repository = totp_credential_repository
        self._backup_code_repository = backup_code_repository
        self._trusted_device_repository = trusted_device_repository
        self._email_credential_repository = email_credential_repository
        self._email_auth_code_repository = email_auth_code_repository

    @override
    async def revoke_credentials_for_user(self, realm: str, user_identifier: str) -> None:
        """Forget every second factor ``user_identifier`` holds in ``realm``, and announce each."""
        held, notice_recipient = await self._held(realm, user_identifier)
        if self._trusted_device_repository is not None:
            await self._trusted_device_repository.remove_all(realm, user_identifier)
        if self._backup_code_repository is not None:
            await self._backup_code_repository.remove_all(realm, user_identifier)
        if self._email_auth_code_repository is not None:
            await self._email_auth_code_repository.remove_all(realm, user_identifier)
        if self._totp_credential_repository is not None:
            totp_credentials = self._totp_credential_repository
            for credential in (
                await totp_credentials.find_pending(realm, user_identifier),
                await totp_credentials.find(realm, user_identifier),
            ):
                if credential is not None:
                    await totp_credentials.remove(credential)
        if self._email_credential_repository is not None:
            await self._email_credential_repository.remove_all(realm, user_identifier)
        user = InMemoryUser(user_identifier)
        for kind in held:
            _ = await self._event_dispatcher.dispatch(
                FactorChangedEvent(
                    user,
                    realm,
                    kind,
                    "removed",
                    notice_recipient=notice_recipient if kind == "email" else None,
                ),
            )

    async def _held(self, realm: str, user_identifier: str) -> tuple[list[str], str | None]:
        """Return each kind of factor ``user_identifier`` holds, and the address confirmed."""
        held: list[str] = []
        trusted_devices = self._trusted_device_repository
        if trusted_devices is not None and await trusted_devices.list(realm, user_identifier):
            held.append("trusted_device")
        backup_codes = self._backup_code_repository
        if backup_codes is not None and await backup_codes.find_unused(realm, user_identifier):
            held.append("backup_codes")
        totp_credentials = self._totp_credential_repository
        if totp_credentials is not None and (
            await totp_credentials.find(realm, user_identifier) is not None
            or await totp_credentials.find_pending(realm, user_identifier) is not None
        ):
            held.append("totp")
        addresses = self._email_credential_repository
        confirmed = None if addresses is None else await addresses.find(realm, user_identifier)
        if addresses is not None and (
            confirmed is not None
            or await addresses.find_pending(realm, user_identifier) is not None
        ):
            held.append("email")
        return held, None if confirmed is None else confirmed.get_recipient()

"""Builders for the stored models, so a test says only what it cares about.

The repositories, the revoker and the wiring all deal in the same stored models,
and a test about a claimed time step has no business spelling out a secret, a
realm and an instant to get an enrolment. Everything here builds a real model
— nothing is a double — and every parameter has a default a test can leave
alone.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Final

from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode
from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.model.trusted_device import TrustedDevice

__all__ = [
    "EARLIER",
    "LATER",
    "NOW",
    "a_backup_code",
    "a_totp_credential",
    "a_trusted_device",
    "an_email_auth_code",
    "an_email_credential",
]

#: Where the frozen clock of these tests stands.
NOW: Final[datetime] = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)

#: An instant comfortably after :data:`NOW`: when a trust ends, by default.
LATER: Final[datetime] = NOW + timedelta(days=14)

#: An instant comfortably before :data:`NOW`.
EARLIER: Final[datetime] = NOW - timedelta(hours=1)


def a_totp_credential(
    identifier: str = "totp-1",
    realm: str = "default",
    user_identifier: str = "ada",
    *,
    secret: str = "encrypted-secret",  # noqa: S107 -- stands for a secret the encrypter wrote
    created_at: datetime = NOW,
    confirmed_at: datetime | None = None,
    credential_class: type[AbstractTotpCredential] = TotpCredential,
) -> AbstractTotpCredential:
    """Return an enrolment of ``user_identifier`` in ``realm``, confirmed when told when."""
    credential = credential_class(
        identifier,
        realm,
        user_identifier,
        secret=secret,
        created_at=created_at,
    )
    return credential if confirmed_at is None else credential.confirm(confirmed_at)


def a_backup_code(
    identifier: str = "code-1",
    realm: str = "default",
    user_identifier: str = "ada",
    *,
    code_hash: str = "hashed-code",
    created_at: datetime = NOW,
    code_class: type[AbstractBackupCode] = BackupCode,
) -> AbstractBackupCode:
    """Return an unspent backup code of ``user_identifier`` in ``realm``."""
    return code_class(
        identifier,
        realm,
        user_identifier,
        code_hash=code_hash,
        created_at=created_at,
    )


def a_trusted_device(
    identifier: str = "device-1",
    realm: str = "default",
    user_identifier: str = "ada",
    *,
    firewall: str = "main",
    token_hash: str = "hash-1",  # noqa: S107 -- stands for a validator's keyed hash
    factor_generation: str = "generation-1",
    created_at: datetime = NOW,
    expires_at: datetime = LATER,
    label: str | None = None,
    device_class: type[AbstractTrustedDevice] = TrustedDevice,
) -> AbstractTrustedDevice:
    """Return a browser ``user_identifier`` trusted in ``realm``, never rotated."""
    return device_class(
        identifier,
        realm,
        user_identifier,
        firewall=firewall,
        token_hash=token_hash,
        factor_generation=factor_generation,
        created_at=created_at,
        expires_at=expires_at,
        label=label,
    )


def an_email_credential(
    identifier: str = "email-1",
    realm: str = "default",
    user_identifier: str = "ada",
    *,
    recipient: str = "ada@example.com",
    created_at: datetime = NOW,
    confirmed_at: datetime | None = None,
    credential_class: type[AbstractEmailCredential] = EmailCredential,
) -> AbstractEmailCredential:
    """Return an address of ``user_identifier`` in ``realm``, confirmed when told when."""
    credential = credential_class(
        identifier,
        realm,
        user_identifier,
        recipient=recipient,
        created_at=created_at,
    )
    return credential if confirmed_at is None else credential.confirm(confirmed_at)


def an_email_auth_code(
    identifier: str = "emailed-1",
    realm: str = "default",
    user_identifier: str = "ada",
    *,
    credential_identifier: str = "email-1",
    purpose: str = "sign_in",
    code_hash: str = "keyed-hash",
    sent_at: datetime = NOW,
    expires_at: datetime | None = None,
    code_class: type[AbstractEmailAuthCode] = EmailAuthCode,
) -> AbstractEmailAuthCode:
    """Return an unspent code sent to ``user_identifier`` in ``realm``, ten minutes long."""
    return code_class(
        identifier,
        realm,
        user_identifier,
        credential_identifier=credential_identifier,
        purpose=purpose,
        code_hash=code_hash,
        sent_at=sent_at,
        expires_at=expires_at if expires_at is not None else sent_at + timedelta(minutes=10),
    )

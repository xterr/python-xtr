# Storage: where the factors live

## The models and their repositories

| Model | Repository | One per |
|---|---|---|
| `TotpCredential` | `TotpCredentialRepositoryInterface` (`find` the confirmed app, `find_pending` the one begun, `save`, `remove`, `claim_time_step`) | user and realm: one confirmed, one begun |
| `BackupCode` | `BackupCodeRepositoryInterface` (`find_unused`, `replace_all`, `spend`, `remove_all`) | code |
| `TrustedDevice` | `TrustedDeviceRepositoryInterface` (`find`, `list`, `save`, `remove`, `remove_all`, `rotate`, `clear_expired`) | browser |

Each model has an `*Interface`, an `Abstract*` base carrying the behaviour, and the shipped class.
Every model carries `realm` and `user_identifier`; nothing points at the users' table.

## Choosing `persistence`

```python
from xtr_security_two_factor.bundle import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
    TwoFactorConfig,
)

TwoFactorConfig(persistence=OrmPersistenceConfig(connection="default", table_prefix="two_factor_"))
TwoFactorConfig(persistence=InMemoryPersistenceConfig())  # tests and demonstrations
```

- **Unset**: every store refuses when first asked for, naming `persistence`.
- **`OrmPersistenceConfig`**: needs the `orm` extra and the orm bundle active (refused at build
  otherwise). Tables `{prefix}totp_credential`, `{prefix}backup_code`, `{prefix}trusted_device`
  join the connection's definitions; `orm:migrations:diff` writes them. Each read and write runs
  in a unit of work of its own and commits, never in the request's unit.
- **`CustomPersistenceConfig`**: the application's own registered services, each optional —
  `totp_credential_repository`, `backup_code_repository`, `trusted_device_repository`,
  `credentials_revoker`. A factor switched on with no store named is refused at build.

## The application's own model class

```python
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from xtr_security_two_factor import AbstractTotpCredential
from xtr_security_two_factor.bundle import (
    OrmPersistenceConfig,
    TotpCredentialConfig,
    TwoFactorConfig,
)
from xtr_security_two_factor.persistence.mapping import TotpCredentialMappingMixin

from app.models import Base


class AppTotpCredential(TotpCredentialMappingMixin, AbstractTotpCredential, Base):
    __tablename__ = "app_totp_credential"
    __table_args__ = (UniqueConstraint("realm", "user_identifier", "confirmed"),)

    _identifier: Mapped[str] = mapped_column("identifier", String(64), primary_key=True)


TwoFactorConfig(
    persistence=OrmPersistenceConfig(),
    totp_credential=TotpCredentialConfig(classname=AppTotpCredential),
)
```

`BackupCodeConfig` and `TrustedDeviceConfig` take a `classname` the same way; the shipped table of
a model mapped by the application is left out.

## Races

Every write two requests could race over is a compare-and-set: `claim_time_step` (an app's code
accepted once), `spend` (a backup code spent once), `rotate` (a trust cookie's validator changed
once). A repository of the application's own must keep that guarantee.

## Secrets at rest

An app's secret is stored encrypted by `AesGcmSecretEncrypter` under `encryption_keys`: the
first key encrypts, every key decrypts, and each ciphertext names its key by an identifier. A
secret that does not decrypt raises `SecretDecryptionError`. Each secret is bound to its
enrolment's identifier as associated data, so it cannot be moved to another enrolment: copied
under another identifier, it does not decrypt. It binds the secret to its enrolment, not the
enrolment to its user: whoever can write the store can still move or swap whole records —
identifier, secret and all — and they read back, so guard write access to the store. An encrypter
of your own must honour `encrypt(..., associated_data=...)` and `decrypt(..., associated_data=...)`
the same way.

## Forgetting a user

`CredentialsRevokerInterface` forgets every factor of a user in a realm —
`await revoker.revoke_credentials_for_user("default", "ada")` — trusted browsers first — then
announces each kind the user held (`trusted_device`, `backup_codes`, `totp`, `email`) as removed on
`FactorChangedEvent`. A revoker of the application's own (`credentials_revoker=`) must announce the
same way: it is part of the contract. The `two-factor:disable <user>` command uses it.

The commands that change factors — `disable`, `backup-codes:generate`, `trusted-devices:forget` —
go through the services, so they announce as the routes do; `clear-expired` announces nothing.

## Commands (xtr-console installed)

| Command | Registered |
|---|---|
| `two-factor:status <user> [--realm]` | always — an address shown masked, `a***@e***.com` |
| `two-factor:disable <user> [--realm]` | always |
| `two-factor:backup-codes:generate <user> [--realm]` | with `backup_codes` |
| `two-factor:trusted-devices:list <user> [--realm]` | with `trusted_device` |
| `two-factor:trusted-devices:forget <user> [<identifier> \| --all] [--realm]` | with `trusted_device` |
| `two-factor:clear-expired` | with `trusted_device` or `email` — the trusts and the emailed codes that ended; run it on a schedule |
| `two-factor:dev:code <user> [--realm] [--pending]` | with `totp`, in `dev` only — prints the app's current code (`--pending`: the enrolment begun), never the secret |

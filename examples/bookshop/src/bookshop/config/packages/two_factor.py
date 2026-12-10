"""The second sign-in step of the shop firewall: the factors it offers, and where they live.

An authenticator app (``totp``) and backup codes are offered; ``issuer`` is the name the app
shows beside the account. ``recency_requires_second_factor`` and ``enrollment`` switch the
step's own enrolment routes on — served by `config/routes/two_factor.py` under
`/account/two-factor` — so every change of a factor asks for a recent sign-in that proved a
second factor: a browser trusted to skip the step, or a session past its window, manages
nothing. Trusted browsers and codes by email stay off: the first is a risk decision NIST SP
800-63B-4 bounds, and the second is for low-assurance step-up only — never an application whose
password reset goes through the same mailbox.

The users' enrolments are kept in this process, which forgets them when it ends — swap
``InMemoryPersistenceConfig()`` for ``OrmPersistenceConfig()`` (the package's `orm` extra, with
the orm bundle active) and generate the revision with ``orm:migrations:diff`` as soon as they
have to outlive a restart.

``TWO_FACTOR_ENCRYPTION_KEY`` is the key an app's secret is encrypted under — the base64url of
32 random bytes. ``TWO_FACTOR_THROTTLING_SECRET`` derives the keys the submitted codes are
counted under, read by the shop firewall's `TwoFactorThrottlingConfig` in
`config/packages/security.py`. No variable is read while the application builds: the first
sign-in through the step, or the first enrolment, reads them and names a missing one.
"""

from __future__ import annotations

from xtr_dependency_injection import configure, env
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TwoFactorConfig,
)

__all__ = ["two_factor"]


@configure
def two_factor() -> TwoFactorConfig:
    """Offer an authenticator app and backup codes, enrolments kept in this process."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=TotpConfig(enabled=True, issuer="The Bookshop"),
        backup_codes=BackupCodesConfig(enabled=True),
        encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),),
        # The enrolment routes are served by config/routes/two_factor.py; every
        # change of a factor asks for a recent sign-in that proved a second one.
        recency_requires_second_factor=True,
        enrollment=EnrollmentConfig(enabled=True),
    )

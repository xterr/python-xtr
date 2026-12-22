---
name: xtr-security-two-factor
description: How to add a second sign-in step to an xtr security firewall with xtr-security-two-factor. Use when a login must ask for a code after the password, when wiring TwoFactorBundle, TwoFactorAuthenticatorConfig or TwoFactorConfig, enrolling an authenticator app (TotpEnrollment), sending codes by email (EmailConfig, EmailEnrollment, the resend), issuing backup codes, letting users trust a browser, serving the step's enrolment routes (EnrollmentConfig, TwoFactorEnrollmentForm), rendering the code form with TwoFactorForm, writing the rules IS_AUTHENTICATED_2FA_IN_PROGRESS and IS_AUTHENTICATED_FULLY, throttling codes, keeping factors in memory, a database or the application's own repositories, writing a TwoFactorProviderInterface or TwoFactorConditionInterface, answering an OpenID Connect prompt=login or max_age, reading amr, running the two-factor commands, or fixing InvalidConfigurationError, InvalidTwoFactorCodeError, AuthCodeNotSentError or a throttled code.
---

# xtr-security-two-factor

After a first factor — a form login, a JSON login, an OpenID Connect login — a user who enrolled a
second factor holds a *pending* token: no role, kept in the firewall's session, reaching only the
code form, the public pages and the logout. A code from an authenticator app, a code sent by
email or a backup code finishes the sign-in; a browser the user trusted skips the step.

Firewalls, access rules, form login and user providers belong to the family: load the
`xtr-security` skill for those. The OpenID Connect provider is `xtr-security-openid-connect-server`.

## Quick reference

- List `TwoFactorBundle` (`xtr_security_two_factor.bundle`); it brings the security family. It
  builds and boots with no configuration and offers no factor until `TwoFactorConfig` turns one on.
- A firewall gains the step by listing `TwoFactorAuthenticatorConfig()` beside its first factor,
  on a firewall with `stateless=False`. Defaults: form at `/2fa`, check at `/2fa_check`.
- Access rules, narrow first: the login page `PUBLIC_ACCESS`, `^/2fa`
  `IS_AUTHENTICATED_2FA_IN_PROGRESS`, everything needing a finished sign-in
  `IS_AUTHENTICATED_FULLY`. A pending sign-in satisfies `IS_AUTHENTICATED` — never guard with it.
- Four secrets, all the application's, none generated, each checked at first use:
  `TWO_FACTOR_ENCRYPTION_KEY` (`encryption_keys`), `TWO_FACTOR_THROTTLING_SECRET`
  (`throttling.secret`), `TWO_FACTOR_TRUSTED_DEVICE_SECRET` (`trusted_device.secret`),
  `TWO_FACTOR_EMAIL_SECRET` (`email.secret`). Each secret is 32 bytes at least and its own:
  `secrets.token_urlsafe(32)` writes one.
- Throttling is on by default and needs a registered `StorageInterface` (xtr-rate-limiter).
- The code form page takes `Annotated[TwoFactorFormContext, TwoFactorForm()]`.
- Enrolment: `TotpEnrollment.begin(user)` / `.confirm(user, code)` — a user class implementing
  `TotpAccountNameInterface` (`get_totp_account_name()`) names the account the app shows; the
  enrolment stays keyed by the identifier;
  `EmailEnrollment.begin(user, address)` / `.confirm(user, code)`;
  `BackupCodeManagerInterface.generate(user)`. Put those pages behind `IS_AUTHENTICATED_FULLY` —
  or switch the step's own enrolment routes on (`EnrollmentConfig(enabled=True)`, with
  `recency_requires_second_factor=True`).
- `TwoFactorAuthenticationCompleteEvent` is the moment a user is really signed in.

## Give a firewall the step

```python
# app/config/packages/security.py
from xtr_dependency_injection import configure, env
from xtr_security.bundle import (
    AccessControlConfig,
    AutoHasherConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    LogoutConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser
from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig

USERS = {"ada": {"password": "$argon2id$v=19$m=65536,...", "roles": ["ROLE_USER"]}}


@configure
def security() -> SecurityConfig:
    return SecurityConfig(
        password_hashers={InMemoryUser: AutoHasherConfig()},
        providers={"users": InMemoryUserProviderConfig(users=USERS)},
        access_control=(
            AccessControlConfig(path=r"^/login$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/logout$", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                logout=LogoutConfig(),
                authenticators=(
                    FormLoginConfig(login_path="/login", enable_csrf=True),
                    TwoFactorAuthenticatorConfig(
                        enable_csrf=True,
                        throttling=TwoFactorThrottlingConfig(
                            secret=env("TWO_FACTOR_THROTTLING_SECRET"),
                        ),
                    ),
                ),
            ),
        },
    )
```

- Keep `enable_csrf=True` on the step and on the `FormLoginConfig`: the step's is refused without
  the form login's.
- `LogoutConfig()` on a stateful firewall asks the logout for a forgery token, so a bare
  `/logout` is a `403`: render it with `LogoutUrlGenerator.get_logout_form()` (below).
- Beside a `JsonLoginConfig`, name the firewall's `entry_point`; with `json=True` the step answers
  `401 {"error": "two_factor_required", "providers": [...]}` instead of redirecting.
- Two firewalls whose user identifiers overlap set different `realm` values.
- A finished sign-in goes to the page kept for its return trip only when it is on the request's
  own origin, else to `default_target_path` — a path opening with one `/` or an absolute
  `http(s)` URL. `success_handler`, `failure_handler` and `authentication_required_handler` name
  the application's own classes, of any lifetime.
- Firewalls sharing a `context_key` each list the step, setting `realm`, `multi_factor`,
  `pending_lifetime`, `post_only`, `enable_csrf` and `throttling` alike: each finishes the others'
  pending sign-ins, so the build is refused otherwise. They count codes in one count.
- Register the stores the firewall needs: a `SessionStorageInterface` (the pending sign-in) and a
  `StorageInterface` (the code counts) — `MemorySessionStorage()` and `InMemoryStorage()` in one
  process.

## Offer the factors

```python
# app/config/packages/two_factor.py
from xtr_dependency_injection import configure, env
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    OrmPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        persistence=OrmPersistenceConfig(),  # the orm extra, with the orm bundle active
        totp=TotpConfig(enabled=True, issuer="Shop"),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret=env("TWO_FACTOR_TRUSTED_DEVICE_SECRET"),
            signature_properties=("password",),
        ),
        encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),),
    )
```

- `encryption_keys` is a tuple: the first key encrypts, every key decrypts. Rotate by putting the
  new key first. A key is the base64url of 32 random bytes.
- With `OrmPersistenceConfig()`, write the tables with `orm:migrations:diff`; the package ships
  the mapping, not the revision. Storage variants: [references/storage.md](references/storage.md).
- Trusted browsers are off by default: a cookie is not an authenticator (NIST 800-63B-4). Turn
  them on as a risk decision, and schedule `two-factor:clear-expired`.
- Codes by email: `email=EmailConfig(enabled=True, secret=env("TWO_FACTOR_EMAIL_SECRET"),
  sender="no-reply@example.com")`, with the `mailer` extra and `MailerBundle` listed — or
  `email.mailer` naming an `AuthCodeMailerInterface` of your own. The firewall's step must count
  its codes (`throttling` set), and a `StorageInterface` counts the codes sent. Sending, limits,
  the resend and the emails: [references/providers.md](references/providers.md).

## Write the code form and the enrolment pages

```python
from typing import Annotated

from fastapi import Body, FastAPI
from xtr_dependency_injection import Injected
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_security_http import CurrentUser, LogoutUrlGenerator
from xtr_security_two_factor import (
    BackupCodeManagerInterface,
    TotpEnrollment,
    TwoFactorForm,
    TwoFactorFormContext,
)

app = FastAPI()


@app.get("/2fa")
async def two_factor_form(
    form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    csrf_token_manager: Injected[CsrfTokenManagerInterface],
) -> dict[str, object]:
    csrf_token = None
    if form.csrf_token_id is not None:
        csrf_token = (await csrf_token_manager.get_token(form.csrf_token_id)).get_value()
    return {
        "provider": form.provider_name,
        "error": None if form.error is None else form.error.get_message_key(),
        "action": form.check_path,
        "code_field": form.auth_code_parameter_name,
        "trusted_field": form.trusted_parameter_name if form.display_trusted_option else None,
        "csrf_field": form.csrf_parameter_name,
        "csrf_token": csrf_token,
    }


@app.get("/")
async def home(
    user: Annotated[UserInterface, CurrentUser()],
    logout_url_generator: Injected[LogoutUrlGenerator],
) -> dict[str, object]:
    return {  # the logout: post form["fields"] to form["action"]
        "user": user.get_user_identifier(),
        "logout": await logout_url_generator.get_logout_form(),
    }


@app.post("/account/totp")
async def begin_totp(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[TotpEnrollment],
) -> dict[str, str]:
    state = await enrollment.begin(user)  # realm="default" unless the firewall names another
    return {"uri": state.provisioning_uri, "secret": state.secret}


@app.post("/account/totp/confirm")
async def confirm_totp(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[TotpEnrollment],
    code: Annotated[str, Body(embed=True)],
) -> dict[str, bool]:
    return {"confirmed": await enrollment.confirm(user, code)}


@app.post("/account/backup-codes")
async def issue_backup_codes(
    user: Annotated[UserInterface, CurrentUser()],
    backup_code_manager: Injected[BackupCodeManagerInterface],
) -> dict[str, list[str]]:
    return {"codes": list(await backup_code_manager.generate(user))}
```

- The code form posts `form.auth_code_parameter_name` (`_auth_code`) to `form.check_path`; the
  trust checkbox is `_trusted`, shown only when `display_trusted_option` is true.
- `form.error` is shown once: reading it forgets it.
- The app's secret is shown once; draw `provisioning_uri` as a QR code — the package renders none.
- A backup code is accepted wherever an app's code is; it never starts a step on its own. With
  `multi_factor=True` it stands in for each provider in turn, so backup codes alone prove one
  factor however many are owed: leave them off there, or treat such a sign-in as a recovery.

## Serve the step's own routes

The recipe's `config/routes/two_factor.py` mounts two route resources: `two_factor` (the resend,
`POST /2fa/email/resend`, under `^/2fa`) and `two_factor_enrollment` (the status at
`GET /account/two-factor/status` and every factor's enrolment under `/account/two-factor`, behind
`IS_AUTHENTICATED_FULLY`). A route whose feature is off answers `404`. A JSON request
(`Content-Type: application/json` exactly) needs no forgery token; a form carries one and is sent
back `303` to `enrollment.page` — by default `/account/two-factor`, your page beside the routes —
rendered from `Annotated[TwoFactorEnrollmentContext, TwoFactorEnrollmentForm()]`. A sign-in not
finished is denied as the firewall denies any request. Paths, answers, guards and overriding:
[references/routes.md](references/routes.md).

## Write a provider or a condition of your own

A provider is one way of proving the factor; a condition can keep the step from starting.
Signatures, registration, preparation (a code sent before the form) and the decider:
[references/providers.md](references/providers.md).

## Answer `prompt` and `max_age`

With the OpenID Connect provider's prompt step on the same firewall, a sign-in asked for afresh
(`prompt=login`, `max_age` exceeded) proves both factors again, a trusted browser skips nothing,
and a pending step whose password is too old is dropped. `auth_time` is the code's moment;
`amr` is `["mfa", "otp", "pwd"]` after two steps. Every case:
[references/flows.md](references/flows.md).

## Testing

Serve the application over https (the trust cookie is `__Host-` prefixed), freeze the clock, and
compute the app's code the way an app does:

```python
import base64

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.twofactor.totp import TOTP
from xtr_clock import Clock, MockClock
from xtr_http_kernel.testing import override_services


def app_code(secret_base32: str, clock: MockClock) -> str:
    secret = base64.b32decode(secret_base32 + "=" * (-len(secret_base32) % 8))
    return TOTP(secret, 6, hashes.SHA1(), 30).generate(int(clock.now().timestamp())).decode()


async def drive(app) -> None:
    clock = MockClock()
    with override_services(app, {Clock: Clock(clock)}):
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app)
            async with httpx.AsyncClient(
                transport=transport, base_url="https://testserver"
            ) as browser:
                ...  # log in, POST /account/totp, clock.sleep(30), confirm with app_code(...)
```

- Hand the kernel the secrets with `Kernel(..., environ={...})`; with none set the
  application still builds and boots, and the first service needing one fails naming it.
- Move the clock by a period (`clock.sleep(30)`) between two codes: an app's code of a step
  already accepted is refused with `ReusedTwoFactorCodeError`.
- `InMemoryPersistenceConfig()` keeps everything in the test's process.
- Codes by email: list `MailerBundle` (its default `null://` transport), record each
  `MessageEvent` (`xtr_mailer.event`) with an `@as_event_listener`, and read the code out of the
  email's text; move the clock by `resend_interval` before asking for another.
- A fake provider implementing `TwoFactorProviderInterface`, tagged with
  `services.set(FakeProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="totp", method="otp")` — the
  method the one its `get_authentication_method` returns — drives the step with a fixed code.
- Every bundle test suite calls `assert_zero_config(TwoFactorBundle)`.

## Use in an application

1. **Install** — `uv add xtr-security-two-factor` (`[orm]` for a database, `[mailer]` for codes
   by email); xtr-console for the commands, xtr-lock for cross-process counts.
2. **Recipe** — `uv run xtr-recipes recipes:sync` lists `TwoFactorBundle`, writes
   `config/packages/two_factor.py` (an app and backup codes, in memory, the key from
   `TWO_FACTOR_ENCRYPTION_KEY`; trusted browsers, codes by email and the enrolment routes
   commented out) and `config/routes/two_factor.py` (the step's routes at their default paths),
   and adds the four secrets to `.env` with no value. It prints the rest.
3. **Activate** — `TwoFactorBundle: {"all": True}` in `BUNDLES` — `MailerBundle` too for codes by
   email; call `setup(app, kernel)`.
4. **Brings along** — security, clock, event dispatcher and HTTP kernel bundles; the lock bundle
   when xtr-lock is installed. The orm, console, mailer, translation and logging bundles are
   probed, never brought.
5. **Configure** — the firewall's `TwoFactorAuthenticatorConfig` with throttling, the access rules
   (`^/2fa` in progress, `^/account/two-factor` fully), a `StorageInterface` service, a JSON
   login's `entry_point`, `enable_csrf` on both forms, the code form and enrolment pages, the
   logout through `LogoutUrlGenerator`; with a database, the revision; with trusted browsers or
   codes by email, a schedule for `two-factor:clear-expired`.
6. **Environment** — the four secrets in `.env.local` or the deployment's environment.
7. **Ignore** — nothing.
8. **Remove** — `uv run xtr-recipes recipes:remove xtr-security-two-factor`, undo the printed
   steps, `uv remove xtr-security-two-factor`.
9. **Check** — `debug:bundles` shows `two_factor` active; `debug:firewall main` shows the
   `two_factor` authenticator and `TwoFactorAccessListener` at `-220`.

## Errors

Import from `xtr_security_two_factor.exception`; every one derives from `TwoFactorError`, a
`SecurityError`.

| Error | Raised when |
| --- | --- |
| `InvalidTwoFactorCodeError` | A wrong code — the failure handler sends the form back with it |
| `ReusedTwoFactorCodeError` | An app's code of a time step already accepted — shown with a wrong code's text, so the answer tells nobody it was used |
| `ExpiredTwoFactorAuthenticationError` | A pending sign-in older than `pending_lifetime`: the password again |
| `TwoFactorProviderNotFoundError` | A code checked for a provider no longer registered |
| `InvalidConfigurationError` | A setting missing or unusable — a secret at first use, a `default_target_path` no redirect can carry, a stateless firewall, throttling with no `StorageInterface`, `enable_csrf` without the form login's, a `context_key` shared with a firewall not running the step or running one that decides otherwise, ORM persistence without the orm bundle; the message names it |
| `SecretDecryptionError` | A stored app secret that does not decrypt; during a sign-in it surfaces as `AuthenticationServiceError` |
| `InvalidRecipientError` | An address enrolled that is no email address |
| `AuthCodeNotSentError` | The mailer's transport refused an email; the step logs it and answers "could not send" — it never fails a request |

A throttled code raises the family's `TooManyLoginAttemptsAuthenticationError`, as a throttled
password does: `LoginFailureEvent.get_authenticator()` is a `TwoFactorAuthenticator` for a code.

## Do not

- Do not guard a page with `IS_AUTHENTICATED` when it needs a finished sign-in: a pending one
  satisfies it. Use `IS_AUTHENTICATED_FULLY` or a role.
- Do not put the step on a stateless firewall, or leave the code form without an
  `IS_AUTHENTICATED_2FA_IN_PROGRESS` rule.
- Do not generate, commit or hard-code the four secrets; never write them in `.env`.
- Do not turn off throttling (`throttling=None`) in production, nor the firewall's
  `login_throttling`.
- Do not render enrolment or backup-code pages to a pending or remembered sign-in.
- Do not treat `LoginSuccessEvent` as a finished sign-in; listen to
  `TwoFactorAuthenticationCompleteEvent`.
- Do not offer codes by email for a sign-in that must reach AAL2 or ASVS level 3: NIST SP
  800-63B-4 does not accept email as an out-of-band authenticator and ASVS level 3 forbids it.
  They are for low-assurance step-up and account recovery — and never where the password is reset
  through the same mailbox. `amr` says `otp` of them as of an app's code.
- Do not switch `enrollment` on without `recency_requires_second_factor=True` (refused at build),
  nor allow CORS with credentials on `^/2fa` or `^/account/two-factor`.
- Do not store an app's secret, an address or a code yourself; go through `TotpEnrollment`,
  `EmailEnrollment` and `BackupCodeManagerInterface`.

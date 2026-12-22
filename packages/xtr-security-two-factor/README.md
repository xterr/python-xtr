<div align="center">

# xtr-security-two-factor

**A second sign-in step for xtr security: after the first factor, a code from an authenticator app or sent by email, a backup code or a trusted device.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

A password is one secret, and a secret leaks. The [security family](../xtr-security) signs a user
in with one factor; this package adds the second step, after whichever first factor a firewall
runs — a login form, a JSON login, an OpenID Connect login. A user who enrolled a second factor
comes out of the first step holding a *pending* token: it grants no role, it is kept in the
session between the two steps, and only the second factor turns it back into the token the first
factor created.

Four factors ship: codes from an authenticator app ([Authenticator apps](#authenticator-apps)),
codes sent by email ([Codes by email](#codes-by-email)), backup codes
([Backup codes](#backup-codes)), and browsers a user trusts to skip the step for a while
([Trusted devices](#trusted-devices)). A provider of the application's own adds any other
([Providers](#providers)). What a user enrols is kept in a database, in this process, or in stores
the application answers for ([Storage](#storage)), and the step serves routes of its own to enrol
every factor and to ask for an emailed code again ([The step's routes](#the-steps-routes)). The
step answers an authorization server's `prompt` and `max_age` too: a sign-in asked for afresh
proves both factors again ([OpenID Connect](#openid-connect)).

## Install

```sh
uv add xtr-security-two-factor
```

Requires Python 3.14.4+. It depends on the security family's [core](../xtr-security-core) and
[HTTP edge](../xtr-security-http) and its [bundle](../xtr-security), the
[dependency injection](../xtr-dependency-injection) kernel, the
[event dispatcher](../xtr-event-dispatcher) and its [contracts](../xtr-event-dispatcher-contracts),
the [translation contracts](../xtr-translation-contracts), the
[HTTP message contracts](../xtr-http-message-contracts), the
[HTTP foundation](../xtr-http-foundation), the [HTTP kernel](../xtr-http-kernel), the
[rate limiter](../xtr-rate-limiter), the [password hasher](../xtr-password-hasher) and the
[clock](../xtr-clock), the [forgery-token manager](../xtr-security-csrf) and the
[logging contracts](../xtr-logging-contracts) — all come with it, FastAPI with the kernel — and on
[cryptography](https://cryptography.io) for the secrets it stores.

Keeping the users' second factors in a database takes the `orm` extra, which brings the
[ORM](../xtr-orm):

```sh
uv add "xtr-security-two-factor[orm]"
```

Sending codes by email takes the `mailer` extra, which brings the [mailer](../xtr-mailer) and
the [email](../xtr-mime) it writes:

```sh
uv add "xtr-security-two-factor[mailer]"
```

## Quick start

A firewall signing users in with a form and then a code — from an authenticator app, a backup
code, or nothing at all from a browser the user trusts. The package's tests serve this very
application.

### 1. List the bundle

```python
# app/config/bundles.py
from xtr_security_two_factor.bundle import TwoFactorBundle

BUNDLES = {TwoFactorBundle: {"all": True}}
```

It brings the security family along. The [recipe](#use-in-an-application) lists it, writes a
starting `config/packages/two_factor.py`, and adds the three secrets below to `.env`, empty.

### 2. Give a firewall the step, and the rules it needs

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
                stateless=False,  # the pending sign-in waits in the session
                provider="users",
                logout=LogoutConfig(),
                authenticators=(
                    FormLoginConfig(login_path="/login", enable_csrf=True),
                    TwoFactorAuthenticatorConfig(  # the code form at /2fa, checked at /2fa_check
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

- **The rules a pending sign-in needs.** The login page and the logout open to anyone, the code
  form and its check path to a sign-in halfway through (`IS_AUTHENTICATED_2FA_IN_PROGRESS`), and
  everything else to a finished sign-in (`IS_AUTHENTICATED_FULLY`) — an authorization server's
  `/authorize` and the enrolment pages among them. While the step is pending, every other path
  sends the browser to the code form.
- **A forgery token on both forms.** Keep `enable_csrf=True` on the form login and on the step: a
  form carrying none accepts what another site's page submits from the user's browser. The step
  defaults to `False` only because its token is checked beside a form login carrying one
  ([Security notes](#security-notes)).
- **A logout carrying its own token.** `LogoutConfig()` on a stateful firewall asks every logout
  for a forgery token — `enable_csrf` left at `None` — so a bare link or post to `/logout` is
  refused with a `403`. The home page below renders it through the `LogoutUrlGenerator`:
  `get_logout_form()` hands the action and the hidden field to post, `get_logout_path()` a link
  carrying the token in its query.

### 3. Offer the factors

```python
# app/config/packages/two_factor.py
from xtr_dependency_injection import configure, env
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),  # OrmPersistenceConfig() in production
        totp=TotpConfig(enabled=True, issuer="Shop"),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret=env("TWO_FACTOR_TRUSTED_DEVICE_SECRET"),
        ),
        encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),),
    )
```

The three secrets are the application's: set them in `.env.local` or the deployment's
environment. Nothing generates them, and the application builds and boots without them — the
first sign-in or enrolment needing one names it.

### 4. Register the two stores

```python
# app/services.py
from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface


@as_service
def session_storage() -> SessionStorageInterface:
    return MemorySessionStorage()  # where the pending sign-in waits


@as_service
def rate_limiter_storage() -> StorageInterface:
    return InMemoryStorage()  # where the codes submitted are counted
```

### 5. Write the pages

```python
# app/web.py
from typing import Annotated

from fastapi import Body, FastAPI
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup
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
    return {  # render these as an HTML form posting to form.check_path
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
    return {  # render the logout as a form posting its hidden fields to its action
        "user": user.get_user_identifier(),
        "logout": await logout_url_generator.get_logout_form(),
    }


@app.post("/account/totp")
async def begin_totp(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[TotpEnrollment],
) -> dict[str, str]:
    state = await enrollment.begin(user)
    return {"uri": state.provisioning_uri, "secret": state.secret}  # draw the URI as a QR code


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
    return {"codes": list(await backup_code_manager.generate(user))}  # shown this once


setup(app, Kernel("app"))
```

The login page at `/login` is the form login's, rendered as the [security bundle](../xtr-security)
shows. Ada signs in with her password alone until she enrols an app; from then on a browser is
asked for the app's code — or one of her backup codes — and a browser she trusted signs in with
the password alone until the trust ends. The [example application](../../examples/bookshop) does
not use the step: its firewall is a stateless one reading tokens, with no session for a pending
sign-in to wait in.

## Configure

A firewall gains the step by listing a `TwoFactorAuthenticatorConfig`; what every firewall shares
is the bundle's `TwoFactorConfig`. Every class below is importable from
`xtr_security_two_factor.bundle`, and every one builds with no argument.

### One firewall's step: `TwoFactorAuthenticatorConfig`

| Field | Default | What it is |
|---|---|---|
| `check_path` | `"/2fa_check"` | The path the code form is submitted to |
| `auth_form_path` | `"/2fa"` | The path of the application's code form; a pending sign-in is sent there |
| `post_only` | `True` | Only a POST to `check_path` is a submitted code |
| `default_target_path` | `"/"` | Where a finished sign-in goes when no page it was heading for was kept: a path opening with one `/`, or an absolute `http(s)` URL; anything else fails the build, or, read from the environment, every request through the firewall |
| `always_use_default_target_path` | `False` | A finished sign-in always goes to `default_target_path` |
| `auth_code_parameter_name` | `"_auth_code"` | The field the code is submitted under |
| `trusted_parameter_name` | `"_trusted"` | The field asking to trust the browser |
| `remember_me_sets_trusted` | `False` | Asking to be remembered trusts the browser too |
| `multi_factor` | `False` | A user proves every factor enrolled, one after another, rather than any one — a backup code stands in for each ([Backup codes](#backup-codes)) |
| `prepare_on_login` | `False` | A provider sending something first sends it as the first factor succeeds |
| `prepare_on_access_denied` | `False` | A provider sending something first sends it as a pending sign-in is sent to the form — a client speaking JSON is never shown one |
| `enable_csrf` | `False` | The code form carries a forgery token — only beside a form login carrying one; turn it on wherever the form login has it |
| `csrf_parameter` | `"_csrf_token"` | The field the forgery token is submitted under |
| `csrf_token_id` | `"two_factor"` | The id the forgery token is minted under |
| `json` | `False` | The step answers in JSON — a `401` naming the providers owed — rather than with redirects |
| `pending_lifetime` | `600` | Seconds a pending sign-in lasts before the first factor is asked again |
| `realm` | `"default"` | The realm the users' factors are kept under: two firewalls whose user identifiers overlap name two realms |
| `throttling` | `TwoFactorThrottlingConfig()` | How many codes an account may submit ([Throttling](#throttling)); `None` counts nothing |
| `success_handler` | `None` | The application's own service answering a finished sign-in |
| `failure_handler` | `None` | The application's own service answering a code that failed |
| `authentication_required_handler` | `None` | The application's own `AuthenticationRequiredHandlerInterface` answering a sign-in still owing a code; a service of any lifetime |

### The codes an account may submit: `TwoFactorThrottlingConfig`

| Field | Default | What it is |
|---|---|---|
| `secret` | `None` | What the counting keys are derived with — the application's, 32 bytes at least, checked at the first login through the step |
| `limit` | `5` | Codes per window |
| `interval` | `"15 minutes"` | The window, in any span the rate limiter reads |

### The bundle: `TwoFactorConfig`

| Setting | Default | What it is |
|---|---|---|
| `security_tokens` | a password's and every other interactive sign-in's token | The token classes a first factor creates when a second step follows it |
| `ip_whitelist` | `()` | The addresses and networks a sign-in skips the step from — each an address or a CIDR network, one per entry; any other entry stops the build, named (one read from the environment, once it is read) |
| `ip_whitelist_provider` | `None` | The application's own class supplying the allow list per sign-in |
| `two_factor_condition` | `None` | The application's own condition, asked after the built-in ones |
| `two_factor_provider_decider` | `None` | The application's own class picking the provider asked for first |
| `two_factor_token_factory` | `None` | The application's own class creating the pending token |
| `recency_requires_second_factor` | `False` | A sign-in is recent only while its second factor's proof is |
| `second_factor_methods` | `None` | The methods a proof of the second factor is recorded under; left out, those the registered providers record (`otp` for both shipped providers), `otp` while backup codes are offered, and `mfa` always — a first factor proving several at once; set, it is taken as written — list `mfa` to let a passkey sign-in manage factors — and must hold every method a provider records, and `otp` with backup codes, or the build is refused, naming the provider and its method, or backup codes — and never `pwd`, the method a password records |
| `persistence` | `None` | Where the users' factors live ([Storage](#storage)); unset, every store refuses when first asked for |
| `totp_credential` | `TotpCredentialConfig()` | The class the authenticator-app enrolments are |
| `backup_code` | `BackupCodeConfig()` | The class the backup codes are |
| `trusted_device` | `TrustedDeviceConfig()` | Whether users may trust a browser, its cookie, and the class the trusted browsers are |
| `email_credential` | `EmailCredentialConfig()` | The class the email addresses codes are sent to are |
| `email_auth_code` | `EmailAuthCodeConfig()` | The class the codes sent by email are |
| `totp` | `TotpConfig()` | Whether authenticator apps are offered, and the shape of their codes |
| `backup_codes` | `BackupCodesConfig()` | Whether backup codes are offered, and how many a set has |
| `email` | `EmailConfig()` | Whether codes are sent by email, the shape of a code, its limits and its emails ([Codes by email](#codes-by-email)) |
| `enrollment` | `EnrollmentConfig()` | Whether the step's enrolment routes serve ([The step's routes](#the-steps-routes)) — only with `recency_requires_second_factor=True` |
| `encryption_keys` | `()` | The keys an app's secret is encrypted under, the one to encrypt with first ([Secrets at rest](#secrets-at-rest)) |

A class a setting names is the bundle's to register: the container builds it from its constructor,
and the application does not register it itself — the stores a `CustomPersistenceConfig` names
excepted, which are the application's own services.

### The factors

| Class | Field | Default | What it is |
|---|---|---|---|
| `TotpConfig` | `enabled` | `False` | Authenticator apps are offered |
| | `issuer` | `None` | The application's name, as the app shows it |
| | `server_name` | `None` | Written after the account in the app's label, behind an `@` |
| | `algorithm` | `"sha1"` | `sha1`, `sha256` or `sha512` — several apps read SHA-1 alone |
| | `digits` | `6` | Six to eight |
| | `period` | `30` | Seconds a code lasts |
| | `leeway_steps` | `1` | Periods either side a code may belong to |
| `BackupCodesConfig` | `enabled` | `False` | Backup codes are offered |
| | `count` | `10` | Codes in a set |
| `TrustedDeviceConfig` | `enabled` | `False` | Users may trust a browser |
| | `secret` | `None` | What the cookie's validator is hashed with, 32 bytes at least — a tuple rotates it |
| | `lifetime` | `14 * 86400` | Seconds a browser stays trusted, never extended by use |
| | `cookie_name` | `"__Host-two_factor_trusted"` | A prefixed name is held to what its prefix asks for |
| | `cookie_secure`, `cookie_same_site`, `cookie_path`, `cookie_domain` | `True`, `"lax"`, `"/"`, `None` | The cookie's attributes |
| | `signature_properties` | `()` | The user's properties a trust is bound to — `("password",)` ends it on a new password |
| | `honored_on_re_authentication` | `False` | A trusted browser skips the step of a sign-in asked for afresh too |
| | `classname` | `TrustedDevice` | The class the trusted browsers are |
| `EmailConfig` | `enabled` | `False` | Codes are sent by email |
| | `secret` | `None` | What a code is hashed with where it is stored, 32 bytes at least — a tuple rotates it |
| | `sender` | `None` | The address the emails are sent from |
| | `digits` | `6` | Six to eight |
| | `lifetime` | `600` | Seconds a code lasts |
| | `max_attempts` | `5` | Wrong codes a code takes before it is spent |
| | `resend_interval` | `60` | Seconds between two codes sent for one thing; one at least |
| | `send_limit` | `EmailSendLimitConfig(5)` | Codes one user may be sent in a window, for each thing a code is sent for |
| | `recipient_send_limit` | `EmailSendLimitConfig(3)` | Enrolment codes one address may be sent in a window, whoever asks |
| | `subject`, `text_template`, `html_template` | a subject, a text, no HTML | The email of a code — `%%code%%` and `%%minutes%%` written in |
| | `notify_factor_changes` | `True` | A change of the user's factors is told to their confirmed address |
| | `notice_subject`, `notice_text_template`, `notice_html_template` | a subject, a text, no HTML | The email of that change — `%%factor%%` and `%%change%%` written in |
| | `mailer` | `None` | The application's own `AuthCodeMailerInterface` class, in place of the shipped one |
| `EmailSendLimitConfig` | `limit` | — | Codes sent in a window |
| | `interval` | `"1 hour"` | The window, in any span the rate limiter reads |
| `EnrollmentConfig` | `enabled` | `False` | The enrolment routes serve |
| | `page` | `"/account/two-factor"` | Where a form posted to a route is sent back to — the application's own page, served beside the routes; a path of this host, never `//…` or `/\…` |
| | `csrf_token_id`, `csrf_parameter`, `csrf_header` | `"two_factor_enrollment"`, `"_csrf_token"`, `"X-CSRF-Token"` | The forgery token a form carries: its id, its field, its header — the header serving the code form's resend route too, whose token is the code form's own |
| | `result_lifetime` | `60` | Seconds fresh backup codes wait in the session for the page to show them |
| | `secret_display_lifetime` | `600` | Seconds an app begun still shows its secret, to a recent sign-in |

The places the factors live are `OrmPersistenceConfig(connection="default", table_prefix="two_factor_")`,
`InMemoryPersistenceConfig()` and `CustomPersistenceConfig(...)` ([Storage](#storage)).

## The pending token

When the first factor succeeds for a user with a second factor enrolled, a `TwoFactorToken` takes
the place of the token the first factor created, and wraps it until the second step is done:

```python
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser

from xtr_security_two_factor import TwoFactorTokenFactory

user = InMemoryUser("ada", roles=["ROLE_USER"])
first_factor = UsernamePasswordToken(user, "main", ["ROLE_USER"])

pending = TwoFactorTokenFactory().create(first_factor, "main", ["totp", "backup_code"])

assert pending.get_role_names() == ()  # nothing a role allows yet
assert pending.get_user() is user  # the user and the proofs are the wrapped token's
assert pending.get_current_two_factor_provider() == "totp"

pending.prefer_two_factor_provider("backup_code")  # the user picked another way
pending.set_two_factor_provider_prepared("backup_code")
pending.set_two_factor_provider_complete("backup_code")  # the code proved it
assert pending.get_authenticated_token() is first_factor  # what the sign-in ends with
```

- **No role.** A pending token grants nothing a role allows, whatever roles the first factor fixed.
- **The user and the proofs are the wrapped token's.** The firewall reloads the user on every
  request and sets it on the token it holds — the pending one — which hands it on, so the sign-in
  ends with the reloaded user rather than the stand-in a session kept, and with the proof the
  first factor recorded. Its attributes are its own: a mark set on the pending step stays off the
  finished sign-in.
- **Kept in the session** with the token it wraps nested in its state, as any token is, beside the
  providers still pending, the ones prepared and when the step started — read from the factory's
  clock, so a test freezes it with `TwoFactorTokenFactory(MockClock(...))`. A session whose wrapped
  token cannot be rebuilt holds no pending token, and the request goes on signed out.
- **Weighed against the wrapped token when the user is reloaded.** The firewall's comparison of a
  reloaded user weighs its roles against the token's, and a pending token has none.
  `PendingTokenRefreshListener` compares against the wrapped token instead, so a pending sign-in
  lasts across the requests between the two steps, while a user whose password or roles changed is
  still signed out. The bundle registers it on the main dispatcher, where the check is announced,
  at its `PRIORITY` — 256, ahead of the check's other listeners.

## Providers

A provider is one way of proving the second factor — an authenticator app, a code sent by email.
It implements `TwoFactorProviderInterface`: whether the user the first factor authenticated has its
factor at all, whether it has something to send before it can check a code, sending it, checking
a code, and the method a proof of it is recorded under — `otp` for a one-time code, as RFC 8176
names it. Every call names the realm the firewall keeps its users' factors under — the context's
`get_realm()`, or the `realm` argument — so one provider serves every firewall without two of them
sharing an enrolment. Declare one under the name a pending token waits on it by, and the method
its proof is recorded under — the one its `get_authentication_method` returns:

```python
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.user.user_interface import UserInterface

from xtr_security_two_factor import AuthenticationContextInterface, as_two_factor_provider


@as_two_factor_provider("sms", method=AuthenticationMethod.SMS)
class SmsTwoFactorProvider:
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool: ...

    def needs_preparation(self) -> bool:
        return True  # a code is texted before the form is shown

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None: ...

    async def validate_authentication_code(
        self, user: UserInterface, authentication_code: str, realm: str
    ) -> bool: ...

    def get_authentication_method(self) -> str:
        return AuthenticationMethod.SMS
```

When a first factor succeeds, `TwoFactorProviderInitiator` asks every provider of a
`TwoFactorProviderRegistry`, in the order they were registered, whether the user has its factor,
handing each the `AuthenticationContextInterface` of that first factor: the request, the token, the
passport, the user and the firewall. When some have, it holds the first factor's token back in a
pending one waiting on them:

```python
from xtr_security_two_factor import (
    AuthenticationContextFactory,
    TwoFactorProviderDecider,
    TwoFactorProviderInitiator,
    TwoFactorProviderRegistry,
    TwoFactorTokenFactory,
)

initiator = TwoFactorProviderInitiator(
    TwoFactorProviderRegistry({"sms": SmsTwoFactorProvider()}, declared_methods={"sms": "sms"}),
    TwoFactorTokenFactory(),
    TwoFactorProviderDecider(),
)
context = AuthenticationContextFactory().create(request, first_factor, passport, "main")
pending = await initiator.begin_two_factor_authentication(context)  # None: no second factor
```

- **One factor at a time.** A user with several is asked first for the one registered first, or
  for the one `TwoFactorProviderDecider` prefers: a user class implementing
  `PreferredProviderInterface` names it. A decider of the application's own
  (`TwoFactorProviderDeciderInterface`) reads the preference from wherever it keeps it.
- **Prepared once.** A provider with nothing to send is counted prepared as the step starts, so a
  client speaking JSON submits its code at once. One that sends something is prepared when its
  firewall asks for it ([The firewall step](#the-firewall-step)), and `TokenPreparationRecorder`
  records that on the pending token: the form shown again sends nothing twice, and a sign-in that
  starts over prepares afresh. A provider whose message could not be sent counts as prepared too:
  showing the form again does not ask a failing mailer again — the user asks for the code again
  from the form, or proves another factor.
- **Declared on the class.** `as_two_factor_provider(alias, method=...)` only records the name and
  the method on the class — both required; the bundle reads them back with
  `two_factor_providers_declared_on` (each a `TwoFactorProviderDeclaration`), registers the
  class, and tags its service `two_factor.provider` (`TWO_FACTOR_PROVIDER_TAG`) with both. A
  subclass declares nothing until it is decorated too, so two classes never answer to one name.
  A provider registered another way — by a factory, by a bundle — is tagged by hand, both named:
  `services.set(SmsTwoFactorProvider).add_tag(TWO_FACTOR_PROVIDER_TAG, alias="sms", method="sms")`;
  a tag naming no method is refused as the application is built, naming the service and its
  name.
- **The method declared is the method recorded.** `second_factor_methods` is derived from the
  methods declared, and checked against them when the application names its own. The registry
  holds each provider's declared method (`TwoFactorProviderRegistry(..., declared_methods=...)`),
  and the proof of a code is recorded under it: a provider whose `get_authentication_method`
  returns another fails the step with `TwoFactorProviderMethodMismatchError` — an
  `AuthenticationError` naming the provider and both methods — before its code is checked.
- **Never a first factor's method.** `pwd`, the method a password records
  (`AuthenticationMethod.PASSWORD`), is refused as a provider's method — declared or tagged — and
  in `second_factor_methods`, the refusal naming it: a sign-in proven by its password alone would
  count as one that proved a second factor. The same holds for any method a first factor of the
  application records and a provider declares too, which the step cannot tell for you: it
  collapses the two factors into one, so give each provider a method no first factor records.
- **`mfa` counts as the second factor.** A first factor stating `mfa`
  (`AuthenticationMethod.MULTIPLE_FACTORS`) proved several factors at once — a passkey that
  checked who holds it — so the step starts for it no more (`MultiFactorProofCondition`), and it
  has proved its second factor: `second_factor_methods`, left out, holds `mfa`. With
  `recency_requires_second_factor`, such a sign-in is recent while its `mfa` proof is; it may
  manage the factors of a user holding one, never asked for `second_factor_required`; and
  confirming a factor adds no `otp` to it. A first factor stating a key held and no more — `pop`
  or `hwk` with `user` — proved one factor, and is asked for the second as a password is. Any
  authenticator recording `mfa` is trusted as a multi-factor proof — NIST SP 800-63B-4 App. B: the
  user-verification flag makes a WebAuthn authenticator a multi-factor cryptographic authenticator
  — so an application's own authenticator, or an identity provider's claim, states `mfa` only
  when that holds. An application naming `second_factor_methods` lists `mfa` to keep this.
- **Two ship.** `totp`, an authenticator app's code ([Authenticator apps](#authenticator-apps)),
  and `email`, a code sent to the user's confirmed address
  ([Codes by email](#codes-by-email)) — each registered once its factor is switched on, and each
  recording its proof as `otp`. Backup codes are no provider: they stand in for whichever one is
  asked for ([Backup codes](#backup-codes)).

## Conditions

Before any provider is asked, the conditions of a `TwoFactorConditionRegistry` decide whether a
second step starts at all, for reasons that have nothing to do with what the user enrolled. They
are asked in order, and the first to say no settles it: the conditions after it are not asked, and
a `TwoFactorAuthenticationSkippedEvent` is dispatched with the request, the first factor's token,
the firewall and the condition that said no (`get_condition()`), so an audit line says why the step
was skipped. It is announced before any provider is asked, so the user may hold no second factor at
all — a remembered sign-in announces one too.

```python
from xtr_event_dispatcher import EventDispatcher

from xtr_security_two_factor import (
    AuthenticatedTokenCondition,
    DefaultIpWhitelistProvider,
    IpWhitelistCondition,
    MultiFactorProofCondition,
    TwoFactorConditionRegistry,
)

conditions = TwoFactorConditionRegistry(
    [
        AuthenticatedTokenCondition(),
        IpWhitelistCondition(DefaultIpWhitelistProvider(["10.0.0.0/8"])),
        MultiFactorProofCondition(),
    ],
    EventDispatcher(),
)
if await conditions.should_perform_two_factor_authentication(context):
    pending = await initiator.begin_two_factor_authentication(context)
```

| Condition | A second step starts unless |
|---|---|
| `AuthenticatedTokenCondition(security_tokens=...)` | the first factor's token is of a class not listed — by default a password's (`UsernamePasswordToken`) and every other interactive sign-in's (`PostAuthenticationToken`). A remembered sign-in and an identity the server vouched for start no step. The class itself must be listed, not a parent: the tokens a bearer credential proves (an OAuth2 access token's, a self-issued JWT's) derive from `PostAuthenticationToken`, and an API client answers no code form — so an interactive authenticator of the application's own that creates a subclass needs that class listed, or its users sign in on the first factor alone |
| `IpWhitelistCondition(ip_whitelist_provider)` | the sign-in came from an address or network on the allow list. The address is the one the server accepted the connection from, as login throttling counts it: behind a proxy, have the server resolve the forwarded headers (`--proxy-headers`). `DefaultIpWhitelistProvider` supplies one list, refusing as it is built an entry that is no address or CIDR network, or several run together with commas; an `IpWhitelistProviderInterface` of the application's own supplies one per sign-in, and an entry it names that holds no address allows nobody |
| `MultiFactorProofCondition()` | the first factor already stated it proved several factors: its `AuthenticationMethodBadge` names `mfa`, as a passkey checking its holder does |
| `TrustedDeviceCondition(trusted_device_manager)` | the sign-in comes from a browser the user trusted ([Trusted devices](#trusted-devices)) — unless it is a re-authentication |

A condition of the application's own implements `TwoFactorConditionInterface`; it is asynchronous,
so it may read a store. Registered as a service whose class derives from the interface — or named
in the bundle's `two_factor_condition` — it is asked after the built-in ones.

## Starting the step on a firewall

A firewall's login runs the step through these listeners, each a subscriber on that firewall's own
dispatcher — a firewall without the second step never meets them. `TwoFactorFactory` registers
them for every firewall listing the step ([Checking the code](#checking-the-code)).

| Listener | Hears | Priority | Does |
|---|---|---|---|
| `AuthenticationTokenListener` | the token a login created | 0 | builds the first factor's context, asks the conditions and then the providers, and puts the pending token in place of the first factor's |
| `AuthenticationSuccessEventSuppressor` | the settled authentication | 255 | stops the event for a pending token: the account check at 256 still weighs the first factor, and nothing after it hears a sign-in that is not finished |
| `SuppressRememberMeListener` | the login's success | -48 | withdraws the remember-me ask of a pending login — the cookie is set at -64 — and marks the pending token, so the step asks for the cookie again when it completes |
| `ReAuthenticationListener` | the login's success | 0 | puts back the re-authentication a pending login's password answered — the login form ends it — and ends it once a proven code finishes a login on that session: until then it stays, whatever login comes next |
| `TrustedDeviceListener` | the login's success | 0 | trusts the browser of a login that finished its second step and asked to — only where users may trust one ([Trusted devices](#trusted-devices)) |

```python
from xtr_event_dispatcher import EventDispatcher

from xtr_security_two_factor import (
    AuthenticationContextFactory,
    AuthenticationSuccessEventSuppressor,
    AuthenticationTokenListener,
    ReAuthenticationListener,
    SuppressRememberMeListener,
)

firewall_dispatcher = EventDispatcher()
firewall_dispatcher.add_subscriber(
    AuthenticationTokenListener("main", conditions, initiator, AuthenticationContextFactory()),
)
firewall_dispatcher.add_subscriber(AuthenticationSuccessEventSuppressor())
firewall_dispatcher.add_subscriber(SuppressRememberMeListener())
firewall_dispatcher.add_subscriber(ReAuthenticationListener())
```

- **A remembered cookie waits for the second factor.** Issued after the first factor alone, it
  would sign the browser in again past the second step, so it is held back and asked for again
  once the step completes.
- **The marks are flags a session keeps.** `TwoFactorTokenAttributes` names them:
  `USE_REMEMBER_ME` on a pending token whose login asked to be remembered, `COMPLETE` on the first
  factor's token the second step hands back finished, `RE_AUTHENTICATION` on a pending token whose
  password answered a re-authentication — what was asked for.
- **No request, no sign-in.** Every condition and provider reads the request the first factor
  arrived with, so a token announced without one — an event built by hand, outside a firewall's
  login — is refused with an `InvalidArgumentError` rather than signed in on its first factor
  alone. The authenticator manager announces every token with its request.

## Checking the code

A firewall gains the second step by listing a `TwoFactorAuthenticatorConfig` beside its first
factor, on a firewall that keeps a session — the pending sign-in waits there between the steps:

```python
from xtr_security.bundle import FirewallConfig, FormLoginConfig

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig

FirewallConfig(
    pattern=r"^/",
    stateless=False,
    provider="users",
    authenticators=(
        FormLoginConfig(login_path="/login"),
        TwoFactorAuthenticatorConfig(check_path="/2fa_check", auth_form_path="/2fa"),
    ),
)
```

`TwoFactorFactory`, the security bundle's `two_factor` authenticator factory, builds what the step
needs on that firewall alone: the authenticator, its three answers, the listeners above, and the
step of its chain with the listeners of the lifecycle around it
([The firewall step](#the-firewall-step)). The package's [bundle](#kernel--bundle) prepends it onto
the security configuration; an application wiring the step without it prepends it from a bundle of
its own, in its `prepend_extension` hook:

```python
from xtr_security.bundle import add_authenticator_factory

from xtr_security_two_factor.factory import TwoFactorFactory

builder.prepend_extension_config("security", add_authenticator_factory(TwoFactorFactory()))
```

- **The submission.** `TwoFactorAuthenticator` handles a POST to `check_path` — any method with
  `post_only=False` — and reads the code under `auth_code_parameter_name` from a form or a JSON
  body. It proves the user the pending sign-in carries, as the firewall reloaded it: an account
  disabled between the two steps is refused by the account check. A submission with no pending
  sign-in is refused.
- **A security context shared.** Firewalls naming one `context_key` restore one another's
  sign-ins, a pending one among them: each holds back, and finishes, a sign-in pending on any of
  them, so the weakest of their steps would decide every one. Each such firewall must run the step,
  and their steps must agree on what finishes a sign-in — `realm`, `multi_factor`,
  `pending_lifetime`, `post_only`, `enable_csrf` and `throttling`, its `limit`, `interval` and
  `secret` too; the bundle refuses the build otherwise, naming the setting and both firewalls.
  Their paths, field names, forgery-token ids and answers may differ. The codes submitted on any of
  them count in one count of the account ([Throttling](#throttling)).
- **A pending sign-in kept too long.** One older than `pending_lifetime` seconds — 600 unless told
  otherwise — is dropped, and its code refused with `ExpiredTwoFactorAuthenticationError`: the
  sign-in starts again from its first factor.
- **The check.** `CheckTwoFactorCodeListener`, on the passport check at 48 — after every check of
  the security family — proves the code with the provider asked for now. The provider must still be
  registered, and prepared; a wrong code fails with `InvalidTwoFactorCodeError`. A proven provider
  states the method of its proof on the passport, so the sign-in records `otp` beside the first
  factor's `pwd`.
- **Recorded once the login succeeded.** The pending sign-in learns the provider was proven, and
  the first factor's token is marked `COMPLETE`, only when the whole login went through: a refusal
  after the code check — a forgery token nothing vouched for, an account the post-check turns
  away — leaves the provider owed and the token unmarked, and the user types a code again rather
  than finding the step skipped.
- **Completion.** One provider proven completes the sign-in — every one the user enrolled, with
  `multi_factor=True`, each asked for in turn. The sign-in ends with the first factor's token,
  marked `TwoFactorTokenAttributes.COMPLETE`, and a remember-me cookie held back after the first
  factor is asked for again.
- **No entry point.** The authenticator never answers a request nothing authenticated, so the
  firewall's entry point stays the first factor's. Beside a JSON login — no entry point either —
  name the firewall's `entry_point` when an access rule needs authentication.
- **A forgery token.** `enable_csrf=True` puts the form's token on the passport; the security
  bundle checks forgery tokens on a firewall whose form login asks for one, so enable it there too.
  The bundle refuses a firewall whose code form carries a token no form login of it does.

Each outcome has its answer, a redirect by default and a JSON body with `json=True`:

| Outcome | Default | `json=True` |
|---|---|---|
| finished | `DefaultAuthenticationSuccessHandler`: to the page kept for the return trip when it is on the request's own origin, or `default_target_path` | `JsonAuthenticationSuccessHandler`: `200`, `{"two_factor_complete": true}` |
| failed | `DefaultAuthenticationFailureHandler`: the error kept for the form, back to `auth_form_path` | `JsonAuthenticationFailureHandler`: `401`, `{"error": "two_factor_failed", "message": ...}` |
| still owed | `DefaultAuthenticationRequiredHandler`: the page a plain `GET` asked for kept, to `auth_form_path` | `JsonAuthenticationRequiredHandler`: `401`, `{"error": "two_factor_required", "providers": [...]}` |

A service type of the application's own in `success_handler`, `failure_handler` or
`authentication_required_handler` — the last an `AuthenticationRequiredHandlerInterface` — answers
instead. Each may be a service of any lifetime, `scoped` included: the one answering a denial on
the main dispatcher is resolved per call, from the request's own unit of work. A JSON failure's
message is the error's public text, translated when the translation bundle is active: in the
`two_factor` domain for the step's own errors, the security family's for the family's.

## Throttling

A code is a few digits: guessed often enough, any code is right, and whoever holds the password
signs in again for a fresh pending sign-in whenever one is used up. So the codes submitted for an
account are counted, and those over the limit refused:

```python
from xtr_dependency_injection import env

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig, TwoFactorThrottlingConfig

TwoFactorAuthenticatorConfig(
    throttling=TwoFactorThrottlingConfig(
        secret=env("TWO_FACTOR_THROTTLING_SECRET"),
        limit=5,
        interval="15 minutes",
    ),
)
```

- **Counted before anything checks it.** `TwoFactorThrottlingListener`, on the passport check at
  2072 — just below the login throttling at 2080 — counts every code submitted on the firewall
  under the account the pending sign-in is for, in the firewall's realm and security context: the
  firewalls sharing a `context_key` finish one another's sign-ins, so they count in one count, and
  a firewall naming none counts in its own. One over the limit is refused with the same
  `TooManyLoginAttemptsAuthenticationError` a throttled password is, carrying the minutes to wait,
  and announced as a `RateLimitExceededEvent` on the firewall's dispatcher.
- **Forgotten by a proven code alone.** Only a sign-in a code finished forgets the count. Proving
  the password again forgets nothing, and neither does a login that proved no code — a
  remember-me cookie, a trusted browser, a login that started no step: the count outlives every
  pending sign-in it was made by.
- **On unless told otherwise.** Five codes a quarter of an hour; `throttling=None` counts nothing,
  and leaves the step to the guesses of whoever holds a password.
- **A secret only the application supplies.** The counting key is the whole keyed digest of the
  security context, the realm and the account, so a store shared across servers keeps no readable
  account. The secret is never generated: the step builds and boots without it, and the listener
  refuses to be built — at the first login of the firewall — naming `throttling.secret`, as it
  refuses a secret shorter than 32 bytes. `python -c "import secrets; print(secrets.token_urlsafe(32))"`
  writes one.
- **Over the application's storage.** The counts are kept by the [rate limiter](../xtr-rate-limiter)
  over the application's `StorageInterface` service, which an application registers as it does for
  login throttling — locking through the lock bundle's default factory when it is active, within
  the process otherwise. The bundle refuses a firewall counting its codes when no such service is
  registered, naming `throttling`.

## While the step is pending

A pending token stands for a user halfway through signing in, and authorization tells it from a
finished sign-in:

- **`TwoFactorAuthenticationTrustResolver`** decorates the trust resolver every reader asks — the
  authenticated voter, the firewall's listeners. A pending token is authenticated: it carries the
  user the first factor authenticated. It is never remembered, never fully authenticated and never
  recent. So a pending sign-in **satisfies `IS_AUTHENTICATED`**, and `CurrentUser()` returns its
  user, on every route the firewall lets it reach — the step's own and the `PUBLIC_ACCESS` ones
  ([The firewall step](#the-firewall-step)). A route that needs a finished sign-in asks for
  `IS_AUTHENTICATED_FULLY`, or for a role, and a pending token is granted neither.
- **`recency_requires_second_factor=True`** makes a sign-in a second factor stands behind recent
  (`IS_AUTHENTICATED_RECENTLY`, `IS_AUTHENTICATED_VERY_RECENTLY`) only while a proof of that factor
  is: a password entered again is not enough. The decorated resolver measures it, in its own
  windows; the methods that count are those the registered providers record — `otp` for the
  shipped ones — and `otp` while backup codes are offered, since a backup code records its proof
  as `otp` whatever the providers declare, and `mfa`, which a first factor proving several at
  once records; unless `second_factor_methods` names them, which must then hold every one of
  those but `mfa`. A sign-in a trusted browser let past its step proved none, and is recent only
  once one is.
- **`TwoFactorInProgressVoter`** grants `IS_AUTHENTICATED_2FA_IN_PROGRESS` to a pending token, and
  nothing else: the attribute of the step's own paths,
  `AccessControlConfig(path="^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS")`.
- **`TwoFactorAccessDecider`** tells whether a pending sign-in may reach a request: a path whose
  rule asks `PUBLIC_ACCESS` or `IS_AUTHENTICATED_2FA_IN_PROGRESS` alone, or the firewall's logout
  path. It reads the rule and decides nothing, so a path asking `IS_AUTHENTICATED` — which a pending
  token satisfies — waits for the second factor with every other path, and so does a path no rule
  names.

```python
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)

from xtr_security_two_factor import TwoFactorAuthenticationTrustResolver

trust_resolver = TwoFactorAuthenticationTrustResolver(AuthenticationTrustResolver())
assert trust_resolver.is_authenticated(pending)
assert not trust_resolver.is_full_fledged(pending)
```

The container decorates the class the security bundle registers the resolver under,
`AuthenticationTrustResolver`, not the interface its readers ask for: the interface is an alias, and
a decoration's target is found before any alias is. A decoration of the class is what the
interface then resolves to, and the decorator derives from that class, because the container
holds a decoration of a class to be one. The bundle registers the decoration and the voter; the
factory builds each firewall's decider over that firewall's rules.

## The firewall step

A firewall listing the second step gains a step in its chain, `TwoFactorAccessListener`, at -220:
once the token is known, just ahead of the access rules at -255. It takes part only while the
request carries a pending sign-in — begun on that firewall, or on one sharing its security
context — and leaves every other request alone:

| The request | What happens |
|---|---|
| a pending sign-in older than `pending_lifetime` | the token is dropped, and `ExpiredTwoFactorAuthenticationError` has the firewall start its entry point: the login page, the page asked for kept to return to |
| the check path | goes on to the authenticator |
| the code form's path | goes on, once `TwoFactorAuthenticationFormEvent` is announced |
| a path whose rule asks `PUBLIC_ACCESS` or `IS_AUTHENTICATED_2FA_IN_PROGRESS` alone, or the firewall's logout path | goes on |
| any other path — one asking `IS_AUTHENTICATED`, `IS_AUTHENTICATED_FULLY` or a role, or one no rule names | `TwoFactorAuthenticationRequiredEvent` is announced, and the required handler answers |

- **The rules are the firewall's own, read and never decided.** `TwoFactorAccessDecider` reads the
  access rules the firewall's access step decides with, gathered from the security configuration the
  same way, for what each asks. Deciding them would let a pending sign-in through every rule it
  satisfies — `IS_AUTHENTICATED` among them — on its first factor alone. The paths a pending sign-in
  uses need a rule: the code form and the check path `IS_AUTHENTICATED_2FA_IN_PROGRESS`, the login
  page `PUBLIC_ACCESS`.
- **Guard what matters with `IS_AUTHENTICATED_FULLY`.** `IS_AUTHENTICATED` and `CurrentUser()` still
  see a pending user on the `PUBLIC_ACCESS` routes it reaches: a route open to anyone that serves
  whoever is signed in serves a sign-in short of its second factor too. Protect `/authorize` — an
  authorization endpoint issues a code to whoever is signed in — and every other sensitive path with
  an `IS_AUTHENTICATED_FULLY` rule, which no pending sign-in is ever granted.
- **A denial sends to the code form.** A route refusing a pending sign-in more than its rule —
  a role, a finished sign-in — would have the firewall start its entry point, the login page, for a
  user who already proved the first factor. `answer_denied_pending_sign_in` — a listener
  function filled per call, building the firewall's `TwoFactorExceptionListener` for the request —
  answers first, on the main dispatcher at 2 — the firewall answers at 1 — with the required
  handler.
- **Prepared when asked.** `TwoFactorProviderPreparationListener` hears the moments that ask for a
  provider to be prepared: the code form shown, always; the first factor's success, with
  `prepare_on_login`; a pending sign-in sent to the form, with `prepare_on_access_denied` — the way
  a client speaking JSON, never shown a form, has its code sent. The code form's ask is answered as
  the form is announced, before the page renders — `prepare_two_factor_provider_for_the_form`, a
  listener of `TwoFactorAuthenticationFormEvent` at -16 — so its first display tells what became
  of the code; every other ask once the response is decided — `prepare_two_factor_provider`, a
  listener of the response at 16. Both are filled by the container per call, prepare before the
  session keeps the token, and record the provider prepared on the pending token: once per sign-in,
  a provider whose message could not be sent included. A response that is a server error, status
  500 or above, prepares nothing — a request that failed sends no code — and leaves the provider
  for the code form to prepare when it is shown.

The page rendering the form takes what it shows through the `TwoFactorForm` route marker:

```python
from typing import Annotated

from xtr_security_two_factor import TwoFactorForm, TwoFactorFormContext


@app.get("/2fa")
async def two_factor_form(
    form: Annotated[TwoFactorFormContext, TwoFactorForm()],
) -> dict[str, object]:
    return {
        "provider": form.provider_name,
        "error": None if form.error is None else form.error.get_message_key(),
        "code_field": form.auth_code_parameter_name,
        "action": form.check_path,
    }
```

`TwoFactorFormContext` names the provider a code is asked for and the others still pending, the
error the last code failed with — shown once, forgotten as it is read —, the fields the form
submits the code, the wish to trust the browser and its forgery token under, the forgery token's
id when the form carries one, where the form is submitted, the firewall's logout path, and
`display_trusted_option` — whether to offer to trust the browser: only where users may, the
manager lets this user, and the code asked for is the last the sign-in owes. A request no pending
sign-in made is refused with `AccessDeniedError`.

## Events

Every moment of the second step is announced as an event of its own class, a sign-in's naming the
firewall it happened on; a listener subscribes to the class, or to the name
`TwoFactorAuthenticationEvents` holds for it. The conditions announce a skipped step, the
authenticator every submitted code and what came of it, the code check the code's own moments,
and the firewall step a form shown and a sign-in sent to it; the emailed codes and the step's
enrolment routes announce the rest, naming the realm.

| Event | Name | Carries | Announced when |
|---|---|---|---|
| `TwoFactorAuthenticationRequiredEvent` | `REQUIRE` | request, pending token, firewall | a pending sign-in reaches a path it may not use yet, or still owes a provider after a code |
| `TwoFactorAuthenticationFormEvent` | `FORM` | request, pending token, firewall | the code form is requested while the step is pending |
| `TwoFactorAuthenticationAttemptEvent` | `ATTEMPT` | request, pending token, firewall | a code is submitted, before anything checks it |
| `TwoFactorAuthenticationSuccessEvent` | `SUCCESS` | request, the token the code earned, firewall | a code proved one provider |
| `TwoFactorAuthenticationFailureEvent` | `FAILURE` | request, pending token, firewall | a code did not prove the current provider |
| `TwoFactorAuthenticationCompleteEvent` | `COMPLETE` | request, the first factor's token, firewall | the step asks for no other provider: the user is fully signed in |
| `TwoFactorAuthenticationSkippedEvent` | `SKIPPED` | request, the first factor's token, firewall, the condition that said no | a condition kept the step from starting |
| `TwoFactorCodeCheckEvent` | `CHECK` | user, code, firewall | a code is about to be checked |
| `TwoFactorCodeValidEvent` | `CODE_VALID` | user, code, firewall | the provider accepted the code |
| `TwoFactorCodeInvalidEvent` | `CODE_INVALID` | user, code, firewall | the provider refused the code |
| `TwoFactorCodeReusedEvent` | `CODE_REUSED` | user, code, firewall | a code accepted before was submitted again |
| `BackupCodeConsumedEvent` | `BACKUP_CODE_CONSUMED` | user, codes left, firewall | a backup code finished a step |
| `TrustedDeviceAddedEvent` | `TRUSTED_DEVICE_ADDED` | request, user, firewall | the user trusted a browser to skip the step for a while |
| `TrustedDeviceTheftEvent` | `TRUSTED_DEVICE_THEFT` | request, user, firewall | a replaced trust cookie came back: someone holds a copy |
| `EmailCodeSentEvent` | `EMAIL_CODE_SENT` | user, realm, purpose, recipient, until when | a code was handed to the mailer — to sign in, or to confirm an address |
| `TwoFactorEnrolledEvent` | `ENROLLED` | user, realm, factor, the address replaced | a factor was enrolled through the step's routes, or backup codes issued there |
| `TwoFactorRemovedEvent` | `REMOVED` | user, realm, factor, the address removed | a factor was removed through the step's routes |

The services that store a change announce it on the security family's `FactorChangedEvent`
(xtr-security-http), on the main dispatcher, once it is stored — so every way in announces it
alike: the enrolment routes, the console commands, and an application calling the services
itself. `kind` names the factor, `change` is `"enrolled"` — a replacement and a fresh set of
backup codes included — or `"removed"`, and `notice_recipient` is the address replaced or removed,
when it is the address that changes:

| Service | Announces |
|---|---|
| `TotpEnrollment` | `totp` enrolled when `confirm` confirms an app; `totp` removed when `remove` forgets one |
| `EmailEnrollment` | `email` enrolled when `confirm` confirms an address, naming the one it replaced; `email` removed when `remove` forgets one, naming the address confirmed until then |
| `BackupCodeManager` | `backup_codes` enrolled when `generate` issues a set — never when a sign-in spends a code |
| `TrustedDeviceManager` | `trusted_device` removed when `forget` forgets a browser, when `forget_all` forgets at least one, and when a copied cookie forgets them all — never for a trust that ran out or was outlived |
| `CredentialsRevoker` | each kind the user held — `trusted_device`, `backup_codes`, `totp`, `email` — removed, once everything is forgotten |
| the enrolment routes' reader of the factors | `backup_codes` removed when the last factor removed takes the codes with it |

A refused or empty call announces nothing. Every package changing what protects an account
announces on the same event, so one listener hears of them all; the step's notice is one. The
routes' own `TwoFactorEnrolledEvent` and `TwoFactorRemovedEvent` follow the family's event, for an
application auditing what its users did there. An application providing its own revoker announces
each kind it forgets the same way.

The code events keep the code out of their text form — a one-time code is a secret until it is
spent — and a listener writing a log line leaves it out too. `TwoFactorAuthenticationCompleteEvent`,
not the login events the first factor raised, is the moment a user is really signed in.

## Storage

What the second step keeps about a user's factors — an authenticator app's enrolment, the backup
codes, the browsers trusted to skip the step, the email addresses and the codes sent to them — are
stored models, each read and written through a repository of its own, and each kept per realm (a
firewall's `TwoFactorAuthenticatorConfig.realm`):

| Model | Repository | One per | Keeps |
|---|---|---|---|
| `TotpCredential` | `TotpCredentialRepositoryInterface` | user: the app confirmed, and one begun | the app's secret, encrypted; the shape of its codes; whether and when the user proved it; the time step the last accepted code belonged to |
| `BackupCode` | `BackupCodeRepositoryInterface` | code | its hash, never the code; when it was spent |
| `TrustedDevice` | `TrustedDeviceRepositoryInterface` | browser | the keyed hash of its validator and of the one it replaced; the firewall and the generation of the user's factors it was trusted under; until when |
| `EmailCredential` | `EmailCredentialRepositoryInterface` | user: the address confirmed, and one begun | the address, normalised; whether and when the user proved it; when a code sent there last signed the user in |
| `EmailAuthCode` | `EmailAuthCodeRepositoryInterface` | code sent | its keyed hash, never the code; the address it was sent to and what for — to sign in, or to confirm an address; until when; the wrong tries counted; when it was spent |

Where they live is the bundle's `persistence`:

```python
from xtr_dependency_injection import configure

from xtr_security_two_factor.bundle import InMemoryPersistenceConfig, TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(persistence=InMemoryPersistenceConfig())
```

| `persistence` | The factors live |
|---|---|
| `OrmPersistenceConfig(connection="default", table_prefix="two_factor_")` | in a database, on the ORM's connection of that name — needs the `orm` extra and the orm bundle active |
| `InMemoryPersistenceConfig()` | in this process, forgotten when it ends — for tests and demonstrations |
| `CustomPersistenceConfig(...)` | in stores the application answers for, each a service it registers: `totp_credential_repository`, `backup_code_repository`, `trusted_device_repository`, `email_credential_repository`, `email_auth_code_repository`, `credentials_revoker` — each optional |
| unset | nowhere: every store refuses when first asked for, naming `persistence` |

- **Each race decided once.** A code is good once, and two sign-ins submitting it at the same time
  must not both get in. Each repository makes the write two requests could race over a
  compare-and-set that reports which caller won: `claim_time_step` records a time step only where
  no code as late was accepted, `spend` marks a backup code spent only where it was not, `rotate`
  changes a trusted browser's validator only where it is still the one expected; `confirm`
  promotes an address begun only while it is still the one begun, an emailed code's `spend` and
  `record_failure` count only on a code still live, and `mark_used` writes when a code last
  signed in on the confirmed address alone — never by saving the address read whole, which would
  bring back one a confirmation replaced while the code was checked. In a database, each is one
  conditional statement; the in-process repositories decide each without awaiting anything in
  between — exactly one caller wins within the process, and nothing is shared across processes.
- **A user has one authenticator app per realm, and one begun.** `find` reads the app confirmed —
  the one a sign-in asks a code of — and `find_pending` the one begun and not confirmed yet.
  Saving an enrolment replaces the user's enrolment of the same standing, so beginning another
  app leaves the confirmed one working until the new one is confirmed. Issuing backup codes
  replaces every code the user had, spent or not. An email address is kept the same way, and
  issuing a code ends the one sent before for the same thing.
- **The application's own stores.** A store named in `CustomPersistenceConfig` must be a
  registered service — the build is refused naming any that is not; a store left unnamed refuses
  when it is first asked for, naming its setting.
- **In a database, in units of their own.** The stored repositories — `repository.orm` — are
  singletons holding no session: each read and each write opens a unit of work of its own through
  the kernel's scope factory, on the session of that unit, and commits — never the unit of the
  request being served, so a time step claimed is stored before the sign-in it lets in goes on,
  and nothing the application has pending is committed with it.
- **The tables are the application's to migrate.** `{prefix}totp_credential` (a confirmed row and
  a row begun per user and realm, held by a unique key over `realm`, `user_identifier` and
  `confirmed`), `{prefix}backup_code`, `{prefix}trusted_device`, `{prefix}email_credential` (held
  as `{prefix}totp_credential` is) and `{prefix}email_auth_code` — each only while its factor is
  switched on — join the named connection's table definitions while the container is compiled, so
  `orm:migrations:diff` writes them into the application's next revision; none points at another
  table, nor at the users'. Without the orm bundle active, the build is refused naming it and the
  `orm` extra.
- **Forgetting a user's factors.** `CredentialsRevoker` forgets the trusted browsers, the backup
  codes, the emailed codes, the authenticator app and the email addresses of a user in a realm —
  `await revoker.revoke_credentials_for_user("default", "ada")` — through the repositories, the
  trusted browsers first: stopped halfway, a user is asked for a factor they still hold, never let
  past one they lost. Once it is done, each kind the user held is announced removed on
  `FactorChangedEvent` ([Events](#events)). The bundle registers it as
  `CredentialsRevokerInterface`; a `CustomPersistenceConfig` may name the application's own
  instead, which announces each kind it forgets the same way — announcing is part of the
  interface's contract.
- **Classes of the application's own.** `totp_credential`, `backup_code`, `trusted_device`,
  `email_credential` and `email_auth_code` each take a `classname`: a class deriving from
  `AbstractTotpCredential`, `AbstractBackupCode`, `AbstractTrustedDevice`,
  `AbstractEmailCredential` or `AbstractEmailAuthCode`, carrying what the application adds — the
  shipped classes add nothing. In a database the application maps its class
  itself, with the model's mapping mixin for the package's columns, and the shipped table is left
  out:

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
      device_name: Mapped[str | None] = mapped_column("device_name", String(64), nullable=True)


  TwoFactorConfig(
      persistence=OrmPersistenceConfig(),
      totp_credential=TotpCredentialConfig(classname=AppTotpCredential),
  )
  ```

## Secrets at rest

An authenticator app's secret is what every code of it is computed from: whoever reads it off a copy
of the store makes codes as the app does. So it is stored encrypted, by a `SecretEncrypterInterface`
— `AesGcmSecretEncrypter`, AES-256-GCM under keys the application supplies:

```python
from xtr_dependency_injection import configure, env

from xtr_security_two_factor.bundle import TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),))
```

- **A key only the application supplies.** Each key is the base64url of 32 random bytes —
  `python -c "import secrets; print(secrets.token_urlsafe(32))"` writes one. Keys are never
  generated: the step builds and boots without them, and the encrypter refuses to be built — the
  first time a secret is encrypted or read — naming `encryption_keys`. A key that is not the
  base64url of 32 bytes is refused by its place in the setting, never quoted.
- **Replaced without re-encrypting.** The first key encrypts; every key decrypts. Put the new key
  first and keep the old one after it — `(env("TWO_FACTOR_ENCRYPTION_KEY"),
  env("TWO_FACTOR_PREVIOUS_ENCRYPTION_KEY"))` — until every secret is written again: each
  encrypted secret names the key it was written under, by an identifier derived from the key and
  telling nothing of it, never by its place in the list.
- **What is stored.** Unpadded base64url text: a version byte, the key's identifier, a nonce drawn
  for this encryption alone, and the ciphertext with its authentication tag — the version and the
  identifier authenticated with it. Text that was altered, cut short, or written under a key no
  longer configured is refused with `SecretDecryptionError`, never read as something else.
- **Bound to its enrolment's identifier.** Each secret is encrypted with its enrolment's
  identifier as associated data — authenticated with it, never written in the text — so a secret
  cannot be moved to another enrolment: copied into a record of another identifier, it does not
  decrypt, and the sign-in fails as a service error rather than asking for the codes of an app the
  enrolment never held. The identifier binds it because it is drawn with the secret and never
  changes; the realm and the user an enrolment belongs to can, so they bind nothing — a migration
  renaming a user keeps the app working. That is all the binding does: it keeps a secret to its
  enrolment, not an enrolment to its user, so someone who can write the store can still move or
  swap whole records — identifier, secret and all — between users and realms, and they read back.
  Guard who writes the store as you guard the keys.
  A `SecretEncrypterInterface` of the application's own takes the same `associated_data` and
  refuses text read back without it. `secret_binding(identifier)`, exported by the package, is
  that associated data — what code of the application's own reading a stored secret passes to
  `decrypt`.
- **Kept out of the text form.** `TwoFactorConfig` leaves `encryption_keys` out of its `repr`, and
  the encrypter says how many keys it holds, never which.

## Authenticator apps

An authenticator app shows a code computed from a secret and the time — a time-based one-time
password, RFC 6238. The bundle offers it once switched on:

```python
from xtr_dependency_injection import configure, env

from xtr_security_two_factor.bundle import InMemoryPersistenceConfig, TotpConfig, TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=TotpConfig(enabled=True, issuer="Shop"),
        encryption_keys=(env("TWO_FACTOR_ENCRYPTION_KEY"),),
    )
```

A user enrols an app through pages the application writes, with `TotpEnrollment`: beginning draws a
secret, stores it encrypted as an enrolment not yet confirmed, and hands back — once — what the app
is given; the first code the app shows confirms it.

```python
from typing import Annotated

from fastapi import Body
from xtr_dependency_injection import Injected
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_http import CurrentUser

from xtr_security_two_factor import TotpEnrollment


@app.post("/account/totp")
async def begin(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[TotpEnrollment],
) -> dict[str, str]:
    state = await enrollment.begin(user)  # realm="default" unless the firewall names another
    return {"uri": state.provisioning_uri, "secret": state.secret}  # draw the URI as a QR code


@app.post("/account/totp/confirm")
async def confirm(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[TotpEnrollment],
    code: Annotated[str, Body(embed=True)],
) -> dict[str, bool]:
    return {"confirmed": await enrollment.confirm(user, code)}
```

- **Confirmed, then asked for.** `TotpAuthenticatorTwoFactorProvider`, the provider `totp`, asks a
  user for a code only once the enrolment is confirmed: one never finished locks nobody out. Its
  proof is recorded as `otp`. Beginning again leaves the app the user had asked for at every
  sign-in until the new one is confirmed — an enrolment abandoned halfway switches nothing off —
  and confirming the new one replaces it, so put both pages behind `IS_AUTHENTICATED_FULLY`.
  `confirm` weighs a code only against an enrolment begun: with none, it answers `False`, and no
  time step of the app already confirmed is spent outside a sign-in.
- **Each code good once.** `TotpAuthenticator` weighs a code against the current time step and
  `leeway_steps` either side — one by default, so a phone whose clock is a little off still signs
  in — comparing in constant time, every step of the window. The step a code was accepted in is
  claimed in the store, in one step only one sign-in can win: the same code, or one of an earlier
  step, is refused afterwards with `ReusedTwoFactorCodeError`, and `TwoFactorCodeReusedEvent` is
  announced; the user reads what a wrong code shows, which tells whoever guesses nothing. The code
  confirming an enrolment is spent the same way.
- **The URI, not the picture.** `TotpEnrollmentState.provisioning_uri` is the `otpauth://totp/` URI
  an app scans: the label `issuer:account` — `account@server_name` with a `server_name` — the
  secret in base32, unpadded, and the issuer. The hash, the digits and the period are written only
  when they are not the defaults, which several apps ignore. Drawing the QR code is the
  application's; `provisioning_uri()` writes the URI for a `TotpConfiguration` of its own.
- **The account the app shows.** The label's account is the user's identifier, unless the user
  class implements `TotpAccountNameInterface`: its `get_totp_account_name()` — an email address
  rather than an opaque number — is shown instead, trimmed; an empty or blank one falls back to the
  identifier. Only the label changes: the enrolment is stored, and looked up, under the identifier.
- **The shape of the codes.** SHA-1, six digits, thirty seconds unless `TotpConfig` says otherwise;
  each enrolment keeps the shape it was begun with.
- **A secret that cannot be read.** A stored secret that does not decrypt fails the sign-in with the
  family's `AuthenticationServiceError` — refused like any failed login, never a server error.
- **Keys at first use.** Switched on with no `encryption_keys`, the step builds and boots; the
  providers refuse to be built — at the first sign-in through a firewall's step, or the first
  enrolment — naming the setting.

## Backup codes

A backup code is a code from a list the user keeps on paper, for the day the phone is lost: good
once, accepted wherever a provider's code is asked for. The bundle offers them once switched on —
`TwoFactorConfig(backup_codes=BackupCodesConfig(enabled=True))` — and the application issues a set
through a page of its own, with `BackupCodeManagerInterface`:

```python
from typing import Annotated

from xtr_dependency_injection import Injected
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_http import CurrentUser

from xtr_security_two_factor import BackupCodeManagerInterface


@app.post("/account/backup-codes")
async def issue(
    user: Annotated[UserInterface, CurrentUser()],
    backup_code_manager: Injected[BackupCodeManagerInterface],
) -> dict[str, list[str]]:
    return {"codes": list(await backup_code_manager.generate(user))}  # shown this once
```

- **Ten codes of 80 bits.** Each is sixteen base32 characters shown in four groups —
  `ABCD-EFGH-IJKL-MNOP` — and read back however it is typed: dashes and spaces dropped,
  upper-cased. `BackupCodesConfig.count` sets how many a set has; issuing a set replaces every code
  the user had, spent or not.
- **Kept as hashes.** `BackupCodeManager` hashes each code with argon2id — a hasher of the step's
  own, registered under the qualifier `two_factor`, apart from whatever hashes the users'
  passwords — so a copy of the store hands nobody a code. A code is checked against the hash of each
  code the user has left, stopping at the first that matches, in a worker thread; text that is no
  code at all — a six-digit code from an app — is turned away before any hash is checked.
- **Good once.** `invalidate_backup_code` spends a code in the repository's one step, `spend`: of
  two sign-ins submitting one code at once, exactly one gets in. `is_backup_code` tells a code apart
  without spending it; `remaining` counts the codes left.
- **Accepted in place of a code.** `CheckBackupCodeListener`, on the passport check at 64 — ahead of
  the provider's check at 48 — spends a backup code the code form carries, records the proof as
  `otp`, and announces `BackupCodeConsumedEvent` with the codes left, so the application can warn
  the user or issue a new set. Any other code is left to the provider. A code is spent when it is
  checked: a login refused after it has used it up.
- **In place of the provider.** A backup code proves the step without the provider, so one that
  sends its code first need not have sent it: a client speaking JSON, never shown the form that
  would, submits a backup code at once.
- **A step a provider started.** A backup code finishes a second step; it starts none. A user with
  backup codes and no provider enrolled is asked for nothing.
- **Any provider, each in turn.** With `multi_factor=True` a backup code stands in for whichever
  provider is asked for now, so a user may answer every provider owed with codes off the one list —
  which proves one thing they hold, however many providers were owed. Where each factor must be
  proven on its own, leave backup codes off beside `multi_factor`, or treat a sign-in finished
  through them as a recovery: `BackupCodeConsumedEvent` says when one was spent.

## Codes by email

A code sent to an address the user proved they read: six digits, good for ten minutes, once. The
bundle offers it once switched on — with the `mailer` extra installed and the
[mailer](../xtr-mailer) bundle listed, or a mailer of the application's own:

```python
from xtr_dependency_injection import configure, env

from xtr_security_two_factor.bundle import EmailConfig, InMemoryPersistenceConfig, TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        email=EmailConfig(
            enabled=True,
            secret=env("TWO_FACTOR_EMAIL_SECRET"),
            sender="no-reply@example.com",
        ),
    )
```

A user enrols an address through the step's routes ([The step's routes](#the-steps-routes)), or
through a page of the application's own with `EmailEnrollment`:

```python
from typing import Annotated

from fastapi import Body
from xtr_dependency_injection import Injected
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_http import CurrentUser

from xtr_security_two_factor import EmailEnrollment


@app.post("/account/email")
async def begin(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[EmailEnrollment],
    email: Annotated[str, Body(embed=True)],
) -> dict[str, bool]:
    result = await enrollment.begin(user, email)  # an enrolment code is sent there
    return {"sent": result.sent}


@app.post("/account/email/confirm")
async def confirm(
    user: Annotated[UserInterface, CurrentUser()],
    enrollment: Injected[EmailEnrollment],
    code: Annotated[str, Body(embed=True)],
) -> dict[str, bool]:
    return {"confirmed": await enrollment.confirm(user, code)}
```

- **Proven before it counts.** `begin` reads the address — refusing one that is none with
  `InvalidRecipientError`, as it refuses a quoted mailbox (`"ada"@example.com`) and an address
  literal (`ada@[192.0.2.1]`), writing its domain in lower case — keeps it begun, and sends it an
  enrolment code; `confirm` with that code makes it the user's address in one step, replacing the
  one before. Until then the address before keeps receiving the sign-in codes, so an address
  abandoned halfway switches nothing off, and a code sent to one address never confirms another
  begun since. `resend` sends the address begun a fresh code; `remove` forgets the addresses and
  every code sent to them. `begin` and `resend` answer an `EmailResendResult` — sent, the seconds
  to wait, or that the mailer could not send it.
- **Sent when the step asks.** The provider `email` asks a user with a confirmed address for a
  code, and sends one when its firewall prepares it — as the code form is shown, before the page
  renders, or earlier with `prepare_on_login` or `prepare_on_access_denied` — once per sign-in:
  the form shown again sends nothing, and a sign-in started again within `resend_interval` is sent
  nothing either, the code sent before still working.
- **Checked once.** A code is checked by its keyed hash against the one live code sent to the
  address confirmed now — a code sent to an address replaced since proves nothing. A wrong code
  counts against the live one, which the `max_attempts`-th wrong try spends; the account's
  throttling counts every code besides. The right one is spent in one step only one sign-in wins,
  and the use is written on that address alone. Every refusal reads as a wrong code.
- **Sent again on asking.** `EmailCodeResender` — served at `/2fa/email/resend` — sends a pending
  sign-in asked for its emailed code now a fresh code once `resend_interval` has passed, ending
  the one before; `available_in` says how long to wait, as the sender of the codes reads it — the
  interval and the limits both. `Annotated[EmailResendContext, EmailResendForm()]` hands the code
  page what to show: the route's path (`None` when it is not served, or the sign-in is asked for
  another provider's code now), the wait, whether a code was just sent or could not be, and the
  address masked — `a***@e***.com`, all a sign-in proven by its password alone ever learns of it.
- **One at a time.** A code's send slot — one per `resend_interval` — is claimed before the email
  is handed to the mailer, a claim only one request wins: two asking at once send one email. A
  send the mailer refuses still uses its slot, so a failing mailer is not asked again at once.
  The interval is a second at least — `0` is refused as the configuration is read, since without
  a slot nothing would keep two sends apart. Within one process this holds as it is; a
  deployment of several processes needs the lock bundle ([xtr-lock](../xtr-lock)) active for one
  code per interval and for the limits below to hold across them — without it, each process
  claims and counts on its own.
- **Limited.** Beside `resend_interval`, `send_limit` caps the codes one user is sent for one
  thing — five an hour — and `recipient_send_limit` the enrolment codes one address is sent,
  whoever asks — three an hour, the address read as the mailbox it delivers to, its domain in
  ASCII (punycode), its mailbox unquoted, both lower-cased, a `+tag` dropped — so an
  enrolment cannot mail a stranger without end. They count the codes that went out — a send the
  mailer refused costs neither, and one the user's limit holds back costs the address nothing —
  in the application's `StorageInterface`, as the send slot does, under keyed hashes naming
  neither user nor address. A limit reached never fails a sign-in: nothing is sent, and the code
  sent before keeps working; a route answers `429` with `retry_after`.
- **The email.** `MailerAuthCodeMailer` writes it from `subject`, `text_template` and, when set,
  `html_template` — `%code%` and `%minutes%` written in — and hands it to the mailer, which sends
  it in the request or queues it as the application routes `SendEmailMessage`. With the
  [translation](../xtr-translation) bundle active, each template is a key of the `two_factor`
  domain; the package's catalogue carries the defaults. `email.mailer` names a class of the
  application's own implementing `AuthCodeMailerInterface` instead, and the mailer bundle is then
  not needed.
- **An email that could not be sent.** A transport refusing the email raises
  `AuthCodeNotSentError`, which the step reports to the application's logger — with the
  [logging](../xtr-logging) bundle active, naming the error's type and the address masked, never
  the address or the transport's own words — and answers as a code that could not be sent: the
  code form is told so until a code goes out (`EmailResendContext.send_failed`) and still offers
  every other provider, a route answers `503` `{"error": "send_failed"}` — the resend telling the
  code form too, so a page that asks for the code again from a script and is then shown again
  says so — and the code sent before stays live. Any code that goes out ends it — prepared as the
  form is shown, or sent again from the form or by a client speaking JSON — and so does one an
  enrolment sends to the address begun, for the enrolment page. A code that went out but could
  not be kept is answered the same way. Nothing is announced as sent, and no request fails for it.
- **Changes told.** With `notify_factor_changes` — on by default — enrolling, replacing or
  removing a factor, issuing backup codes, or forgetting trusted browsers emails the user's
  confirmed address, or the address replaced or removed when it is the address that changes, from
  the `notice_*` templates — whatever made the change: the step's routes, a console command, or the
  application calling the services. A notice that could not be sent — the transport refusing it,
  the sender left unset, anything else — is logged, redacted as a code's failure is, and undoes
  nothing: the request or command that made the change never fails for it. The notice follows the
  family's `FactorChangedEvent`, once per change, which the services announce
  ([Events](#events)): any package announcing a change through it is told too — a passkey added or
  removed is mailed to the address confirmed in the realm the event names, so register passkeys in
  the realm the step keeps that address in. An application storing a change through its own code
  rather than the services dispatches `FactorChangedEvent` itself, to keep its notices.
- **The secret is what protects the stored codes.** A code is kept as an HMAC-SHA256 under
  `email.secret` of the code and what it was sent for — the purpose, the realm, the user and the
  code's identifier, after a prefix of its own — compared in constant time. Whoever holds the store
  and the secret can try every code offline, so keep the secret apart: 32 bytes at least, never
  generated, and none of the throttling secret, the trusted-device secret or an encryption key — a
  shared one is refused when first used. A tuple rotates it: the first signs, every one verifies.
- **Low assurance.** Whoever reads the mailbox holds the factor, and `amr` says `otp` of an
  emailed code as of an app's ([OpenID Connect](#openid-connect)). Never offer it where the
  password is reset through the same mailbox: one inbox then yields both factors
  ([Security notes](#security-notes)).

## Trusted devices

A user who finished a second step may ask to trust the browser: from it, the next sign-ins ask for
the password alone, until the trust ends. Off unless switched on, with a secret only the
application supplies:

```python
from xtr_dependency_injection import configure, env

from xtr_security_two_factor.bundle import TrustedDeviceConfig, TwoFactorConfig


@configure
def two_factor() -> TwoFactorConfig:
    return TwoFactorConfig(
        trusted_device=TrustedDeviceConfig(
            enabled=True,
            secret=env("TWO_FACTOR_TRUSTED_DEVICE_SECRET"),
            signature_properties=("password",),  # a changed password ends every trust
        ),
    )
```

The code form asks with a checkbox named `trusted_parameter_name` — `_trusted` — which the page
shows when `TwoFactorFormContext.display_trusted_option` says so; with
`TwoFactorAuthenticatorConfig(remember_me_sets_trusted=True)`, asking to be remembered asks it too.

- **A record the server keeps.** `TrustedDeviceManager` stores the browser — the user, the realm,
  the firewall, a label read off its user agent (`Firefox on macOS`), until when — and hands it a
  cookie of two random halves, `selector.validator`: the cookie claims nothing, and only an HMAC of
  the validator, bound to the selector, the realm and the user, is stored. One browser is forgotten
  with `forget`, all of a user's with `forget_all` or the revoker.
- **Honoured for the same sign-in only.** `TrustedDeviceCondition` skips the step for the user,
  realm and firewall the browser was trusted for, while the trust lasts — fourteen days by default,
  `lifetime`, never extended by use — and while the user's second factors are the generation it
  was trusted under (`FactorGeneration`): enrolling, replacing or removing an app or an email
  address, issuing new backup codes, or changing a property named in `signature_properties` ends
  every trust at once — an app or an address begun and not confirmed yet ends none.
  The sign-in records no second factor: its proofs are the password's alone, and its token is
  marked `TwoFactorTokenAttributes.TRUSTED_DEVICE`.
- **Never on a sign-in asked for afresh.** While a re-authentication is pending — an
  authorization server's `prompt=login` or exceeded `max_age`, a recent sign-in demanded — the
  browser is not even weighed, unless `honored_on_re_authentication=True`. It stays pending until
  the code is proven: the login form ends it with the password, and the pending step asks for it
  again, so a password typed again over an abandoned step still owes the code. Put back, the mark
  lasts until a second factor is proven on that session — not until the sign-in that asked for it
  ends: a step abandoned leaves it in the session, and the next login there weighs no trusted
  browser either, though nothing asked it to sign in afresh. That errs on the safe side: such a
  login proves the code once more, and the mark goes with it.
- **A cookie changed each time it is used.** Honouring the browser draws a new validator — in one
  step only one request wins — and hands the browser the new cookie. The one it replaced still
  works for a minute, for a second tab; afterwards it is a copy: every browser of the user is
  forgotten, the cookie cleared, and `TrustedDeviceTheftEvent` announced.
- **Only after a code.** `TrustedDeviceListener` trusts a browser once a login finished the
  whole second step and asked for it — never on a login a trusted browser let through, so no trust
  renews itself. `TrustedDeviceAddedEvent` lets the application tell the user.
- **The cookie on whatever response is sent.** The manager stages the cookie on the request, and
  `TrustedDeviceCookieListener`, on the response at 0 like the remember-me cookie, writes it — the
  success handler's redirect included. `__Host-two_factor_trusted`: Secure, HttpOnly,
  SameSite=Lax, on `/`, with no domain; a prefixed name without what its prefix asks for is
  refused, naming the setting.
- **A secret only the application supplies.** Never generated: the step builds and boots without
  it, and the manager refuses to be built — at the first sign-in weighing a browser — naming
  `trusted_device.secret`. Nothing else waits on it: the condition, the listener trusting a
  browser and the firewall's step are handed a manager the bundle builds the first time one of
  them needs it, so the login page and every other page are served meanwhile; built by hand, they
  take the manager itself. Each secret is 32 bytes at least; a shorter one is refused by its place
  in the setting. A tuple replaces it without forgetting a browser: the first hashes, every one
  verifies.
- **A risk decision.** A trusted browser is a cookie, not an authenticator: whoever copies it skips
  the second factor until it is used again by its owner. A lifetime of a day or less is the only one
  compatible with reauthenticating at an assurance level of two factors; anything longer is the
  application's call.

## OpenID Connect

With the [OpenID Connect provider](../xtr-security-openid-connect-server) hosted on the same
login firewall — its prompt step, `openid_connect_server#prompt_listener`, in the firewall's
`listeners` — a client's `prompt` and `max_age` reach the second step. The rule: **a sign-in
asked for afresh proves every factor again**, and finishing an older step never stands in for it.

| The end-user | The client asks | What happens |
|---|---|---|
| nobody signed in | anything | the login page, then the code form, then back to `/authorize` |
| halfway through, the code owed | `prompt=none` | `login_required` — a pending sign-in is not signed in |
| halfway through | no `prompt`; `max_age` the password is within | the code form, then back to `/authorize`, where the age is weighed again |
| halfway through | `max_age` the password is older than | the pending sign-in is dropped: the password, then the code |
| halfway through | `prompt=login` | the pending sign-in is dropped: the password, then the code |
| signed in | `prompt=login`, or `max_age` exceeded | the password, then the code — a trusted browser skips nothing |
| remembered by a cookie | `max_age` | the password, then the code: a remembered sign-in proved nothing |
| signed in through a trusted browser | nothing more | the password alone, as the trust allows |
| a first factor that proved several (a passkey checking its holder) | anything | no step: `MultiFactorProofCondition` |

- **Dropped, not finished.** The prompt step clears a pending token before it sends the browser to
  the login page, so a code submitted for the old step afterwards is refused, and `/authorize`
  still finds nobody signed in.
- **Marked for the login.** The prompt step marks the session with
  `RE_AUTHENTICATION_PROMPT_LOGIN` or `RE_AUTHENTICATION_MAX_AGE` (from
  `xtr_security_openid_connect_server.prompt`); `TrustedDeviceCondition` reads the mark and
  weighs no trusted browser, unless `honored_on_re_authentication=True`.
- **`auth_time`** is the newest proof: after two steps, the moment the code was proven — when the
  end-user finished signing in.
- **`amr`** lists the methods proven — `["mfa", "otp", "pwd"]` after a password and a code, `["pwd"]`
  through a trusted browser — only those within `max_age` when the client asked one, only those
  proven since the client demanded a fresh sign-in on the way back from one, and `mfa` beside two
  kinds of factor or a first factor that says it proved several: with
  `honored_on_re_authentication=True`, a `prompt=login` a trusted browser answers states `["pwd"]`,
  the code proven before it carried over to the token and left out.
- **`otp` is any one-time code.** An app's code, an emailed code and a backup code are each
  recorded as `otp`, so `amr` cannot tell a client which the end-user typed: a relying party that
  must not accept a code by email cannot read that off the ID token. Offer email only where such
  a code is enough ([Codes by email](#codes-by-email)).
- **Guard `/authorize` with `IS_AUTHENTICATED_FULLY`.** The step holds a pending sign-in back from
  it under any rule but `PUBLIC_ACCESS`, and the endpoint itself answers a sign-in not finished
  with `access_denied` under that one; still, the rule a reader trusts is the one that names a
  finished sign-in.

## The step's routes

The step serves routes of its own, in two route resources the bundle registers and the
application's routes file mounts — the recipe writes `config/routes/two_factor.py`, every route at
its default path. Two resources, because they sit behind two access rules: `two_factor` under the
code form's `IS_AUTHENTICATED_2FA_IN_PROGRESS` (`^/2fa`), `two_factor_enrollment` under
`IS_AUTHENTICATED_FULLY` (`^/account/two-factor`, outside `^/2fa` on purpose).

| Resource | Route | Name | Does | Serves with |
|---|---|---|---|---|
| `two_factor` | `POST /2fa/email/resend` | `two_factor_email_resend` | sends a pending sign-in's code again | `email` |
| `two_factor_enrollment` | `GET /account/two-factor/status` | `two_factor_enrollment_status` | tells the factors held, in JSON | `enrollment` |
| | `POST /account/two-factor/totp` | `two_factor_totp_begin` | begins an app: its `provisioning_uri` and `secret` | and `totp` |
| | `POST /account/two-factor/totp/confirm` | `two_factor_totp_confirm` | confirms it with its `code` | and `totp` |
| | `POST /account/two-factor/totp/remove` | `two_factor_totp_remove` | removes the app | and `totp` |
| | `POST /account/two-factor/backup-codes` | `two_factor_backup_codes_generate` | issues a new set: `codes` | and `backup_codes` |
| | `POST /account/two-factor/email` | `two_factor_email_begin` | begins an address (`email`) and sends it a code | and `email` |
| | `POST /account/two-factor/email/confirm` | `two_factor_email_confirm` | confirms it with its `code` | and `email` |
| | `POST /account/two-factor/email/resend` | `two_factor_email_enrollment_resend` | sends the address begun a fresh code | and `email` |
| | `POST /account/two-factor/email/remove` | `two_factor_email_remove` | removes the address | and `email` |

Every route is there whatever the configuration; one whose feature is off answers `404`, as a
server that never had it would. None is served at `/account/two-factor` itself: that path is the
application's enrolment page, mounted beside the routes and behind the same rule.

- **JSON, or a form sent back.** A request whose body is JSON, or whose `Accept` prefers it, is
  answered in JSON: `200`, `201` or `202` with the result — `{"status": "sent"}`,
  `{"status": "confirmed"}`, the app's URI and secret, the codes — or an error,
  `{"error", "message", "retry_after"?}`: `403` `invalid_csrf_token`, `second_factor_required` or
  `reauthentication_required`; `409` `no_address`, `nothing_begun` or `not_enrolled`; `422`
  `invalid_code` or `invalid_address`; `429` `too_soon` or `too_many_attempts`; `503`
  `send_failed`. The message is generic, translated in the `two_factor` domain. A form post is
  answered `303` — the resend back to the code form, an enrolment action to `enrollment.page` —
  its outcome kept in the session for the page to show once.
- **A forgery token, or exactly JSON.** Every route asks for a valid forgery token — in the form
  field `_csrf_token` or the header `X-CSRF-Token`, minted under the code form's `csrf_token_id`
  for the resend and `enrollment.csrf_token_id` for enrolment — unless the request's
  `Content-Type` is exactly `application/json`, which a page of another site cannot send without
  a CORS preflight. A header token is checked, never trusted for being there. With no
  forgery-token manager registered, only a JSON request gets through. A CORS policy allowing
  credentials on `^/2fa` or `^/account/two-factor` lifts what the preflight guards: keep both out
  of it.
- **The resend, for a sign-in asked for an emailed code.** Only a request carrying a pending
  sign-in whose provider asked for now is `email` is served — a code for a provider not being
  asked would prove nothing — the firewall's denial answering any other; the user and the realm
  are the pending sign-in's, never read off the body.
- **Enrolment, for a finished and recent sign-in.** A sign-in not finished is denied as the
  firewall answers any denial — never with an answer of the route's own: a remembered sign-in is
  sent to sign in through the firewall's entry point, a pending one to its code form. A firewall
  running no step answers `404`; the realm is the firewall's.
  Every action — beginning, confirming, sending again, removing, issuing backup codes, the first
  factor's included — asks `is_authenticated_recently`, with `recency_requires_second_factor=True`,
  which the bundle demands beside `enrollment.enabled`. And where the user holds a confirmed
  factor, the sign-in must carry a proof of one: a sign-in that skipped its step — an allow-listed
  address, a condition — is answered `second_factor_required` and cannot manage factors; one no
  longer recent, or let past the step by a trusted browser, signs in again — `403`
  `reauthentication_required` in JSON, the firewall's entry point for a form, which comes back to
  `enrollment.page`. Either way the session is marked as asked to re-authenticate, so its next
  login proves the second factor even on a trusted browser; the bundle refuses
  `enrollment.enabled` beside `trusted_device.honored_on_re_authentication=True`, under which such
  a user could never prove one again. Confirming a sign-in's first app or address records an `otp`
  proof on it — dated at its latest proof, never later, so a confirmation never keeps a sign-in
  recent longer — and the same session goes on to issue backup codes. A confirmation counts on
  the firewall's code throttling, as a code at the code form does.
- **One rule for every package managing factors.** **`TwoFactorChangeGuard`**
  (`xtr_security_two_factor.enrollment`) answers that question — `second_factor_required`,
  `reauthentication_required` or `recent` — and is what the security family's
  `FactorChangeGuardInterface` resolves to whenever the bundle is active: it is registered from
  the bundle's `load_extension`, before any package registers the recency-only fallback. Another
  package changing what protects an account — passkeys, say — weighs a sign-in by the same rule,
  in the realm the change is made in, and a factor held there asks for its proof **whether or not
  the firewall serving the request runs the step**: a session that skipped it, or one made on a
  firewall without it on the same realm, changes nothing the step protects. So manage passkeys
  and second factors on a firewall where the step runs. What a user enrolled is read the first
  time a sign-in proving no second factor is weighed, whether or not the enrolment routes serve.
  The step's own routes ask `FactorChangeGuardInterface` too, never the class, so one guard
  governs every change of factors in the application. To weigh them by a rule of your own,
  register your guard under the interface itself, from your bundle's `load_extension`: a factory
  annotated to return `FactorChangeGuardInterface` (`services.set(my_factor_change_guard)`). A
  definition under the interface outranks the alias the bundle points there, so yours then
  decides for the step's routes as for every other package's. Aliasing the interface from a
  second bundle is refused at build: two bundles may not both claim it.
- **Removing a factor** ends the user's trusted browsers — their factor generation changes — and,
  for an address, every code sent to it; removing the last factor takes the backup codes too.
- **Secrets shown once.** An app's secret is answered in JSON once; a form's page shows it, read
  back, only to a recent sign-in within `secret_display_lifetime` — it never enters the session.
  Fresh backup codes wait in the session `result_lifetime` seconds for the page to show them once,
  and are dropped unread once that passes, as the next action or read starts.
  Every answer carrying a secret, and a page a marker read one into, is sent
  `Cache-Control: no-store`. Keep the session storage server-side — the shipped ones are — or
  encrypted and signed.

The page is the application's own, at `enrollment.page`, rendered from
`Annotated[TwoFactorEnrollmentContext, TwoFactorEnrollmentForm()]`: the status of each factor,
the path of every route — `None` for one not served — the forgery token's id, field and header,
whether the sign-in is recent or skipped its step, the last action's outcome or error, fresh
backup codes, an app's URI and secret. By default `enrollment.page` is `/account/two-factor`, the
path the routes sit under and none is served at: the application routes its page there, beside
them, and nothing in the routes file needs filtering for it.

Everything is the application's to override:

1. **Move, rename or leave out** a route in `config/routes/two_factor.py` — a prefix on
   `include_router`, a filter on the route's name. The markers find each route by the endpoint it
   calls, so the pages follow.
2. **Replace a controller.** Each route's controller is a plain service registered per request;
   the application overrides it as any bundle service, by defining its type.
3. **Write a route of its own** — filter ours out, and call the public services:
   `EmailCodeResender`, `TotpEnrollment`, `BackupCodeManagerInterface`, `EmailEnrollment`.
4. **The markup** is entirely the application's: `EmailResendContext` on the code page,
   `TwoFactorEnrollmentContext` on the enrolment page.
5. **The email** is `AuthCodeMailerInterface`'s: the templates, translated, or a mailer of the
   application's own ([Codes by email](#codes-by-email)).

## Commands

With the [console](../xtr-console) bundle active, the bundle registers the commands of the
factors offered — the console is probed, never brought along:

| Command | Registered | Does |
|---|---|---|
| `two-factor:status <user> [--realm]` | always | shows the authenticator app and the email address (confirmed, begun, none — the address masked, `a***@e***.com`, as the code page shows it), the backup codes left and the trusted browsers, for the factors offered |
| `two-factor:disable <user> [--realm]` | always | forgets every factor of the user through the revoker — trusted browsers first, the email addresses last |
| `two-factor:backup-codes:generate <user> [--realm]` | with `backup_codes` | issues a new set, replacing the old, and prints it once |
| `two-factor:trusted-devices:list <user> [--realm]` | with `trusted_device` | lists the user's browsers: identifier, label, firewall, trusted, last used, until |
| `two-factor:trusted-devices:forget <user> [<identifier> \| --all] [--realm]` | with `trusted_device` | forgets one browser of the user, or every one |
| `two-factor:clear-expired` | with `trusted_device` or `email` | sweeps the trusted browsers whose trust has ended and the emailed codes that ended — the one to run on a schedule |
| `two-factor:dev:code <user> [--realm] [--pending]` | with `totp`, in the `dev` environment only | prints the code the user's authenticator app shows now, and the seconds it lasts |

A command changing what protects an account goes through the same service a route does, so it is
announced on `FactorChangedEvent` as the route's change is, and the user is told of it
([Events](#events)): `disable` announces each kind forgotten, `backup-codes:generate` the codes
issued, `trusted-devices:forget` the browsers forgotten — nothing when there was none.
`clear-expired` only sweeps what ran out, and announces nothing.

### A code without the phone, in development

A developer signing in as a seeded user rarely holds that user's authenticator app.
`two-factor:dev:code` reads the enrolment's secret and prints the code the app would show now —
`two-factor:dev:code ada` prints the one finishing a real sign-in as `ada`;
`two-factor:dev:code ada --pending` prints the one of the enrolment begun and not confirmed yet,
which confirming it asks for. It is gated twice: the bundle registers it in the
`dev` environment alone, and it refuses to run in any other before reading anything. It prints
the code and how many seconds it lasts — never the secret, never the `otpauth://` URI.

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what removing
it undoes.

- **Install** — `uv add xtr-security-two-factor`, with the `orm` extra to keep the factors in a
  database (`uv add "xtr-security-two-factor[orm]"`) and the `mailer` extra to send codes by email
  (`uv add "xtr-security-two-factor[mailer]"`); install [xtr-console](../xtr-console) beside it
  for the commands, and [xtr-lock](../xtr-lock) for the code counts to lock across processes.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Environment* steps below
  and the part of *Configure* a file can hold, and no other: it lists `TwoFactorBundle`, writes a
  starting `config/packages/two_factor.py` — an authenticator app and backup codes, kept in this
  process, the app's secret encrypted under `TWO_FACTOR_ENCRYPTION_KEY`; trusted browsers, codes
  by email and the enrolment routes in comments — writes `config/routes/two_factor.py`, which
  serves the step's own routes — the resend and the enrolment routes — at their default paths,
  and adds `TWO_FACTOR_ENCRYPTION_KEY`, `TWO_FACTOR_TRUSTED_DEVICE_SECRET`,
  `TWO_FACTOR_THROTTLING_SECRET` and `TWO_FACTOR_EMAIL_SECRET` to `.env` with no value, never
  generated. It prints what a recipe cannot make for you: the secrets' values, the firewall's
  step, the access rules, the rate-limiter storage, a JSON login's entry point, the forgery token
  on both forms and on the logout, calling `setup(app, kernel)` so the routes file is served,
  listing `MailerBundle` — through `xtr-mailer`'s own recipe — for codes by email, the pages, the
  database revision and the scheduled sweep. It neither activates `MailerBundle` nor calls
  `setup` itself.
- **Activate** — `TwoFactorBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`,
  imported from `xtr_security_two_factor.bundle`; to send codes by email through the mailer, list
  `MailerBundle` too, from `xtr_mailer.bundle`. Then call `setup(app, kernel)` where the
  application is served, as the security family requires: it mounts the routes file's routes.
- **Brings along** — the [security](../xtr-security), [clock](../xtr-clock),
  [event dispatcher](../xtr-event-dispatcher) and [HTTP kernel](../xtr-http-kernel) bundles always,
  because this bundle requires them; the [lock](../xtr-lock) bundle when xtr-lock is installed —
  its login throttling and the step's code counts then lock across processes. The orm, console,
  mailer, translation and logging bundles are never brought along: with one active, the step uses
  it.
- **Configure** — with no configuration the bundle builds and boots, offers no factor, and no
  firewall asks for a code. `<app>/config/packages/two_factor.py` returns the `TwoFactorConfig`
  offering the factors and naming where they live — see [Configure](#configure). In
  `<app>/config/packages/security.py`, a firewall with `stateless=False` lists
  `TwoFactorAuthenticatorConfig(throttling=TwoFactorThrottlingConfig(secret=env(...)))` beside its
  first factor, with its login throttling kept on; the access rules open the login page to
  anyone, the code form, its check path and the resend (`^/2fa`) with
  `IS_AUTHENTICATED_2FA_IN_PROGRESS`, and every page needing a finished sign-in — `/authorize`,
  the enrolment routes (`^/account/two-factor`) and pages — with `IS_AUTHENTICATED_FULLY`.
  Register a `StorageInterface` service for the code counts. A JSON login's firewall names its
  `entry_point`; set `enable_csrf=True` on the code form and the form login both. Codes by email
  take `EmailConfig(enabled=True, secret=env("TWO_FACTOR_EMAIL_SECRET"), sender=...)`; the
  enrolment routes take `EnrollmentConfig(enabled=True)` with
  `recency_requires_second_factor=True`. Write the code form page with `TwoFactorForm()` — and
  `EmailResendForm()` to offer the resend — the enrolment page with `TwoFactorEnrollmentForm()`
  at `enrollment.page`, or pages of the application's own over `TotpEnrollment`,
  `BackupCodeManagerInterface` and `EmailEnrollment`, and the logout through
  `LogoutUrlGenerator.get_logout_form()`, which carries the token a stateful firewall's logout asks
  for. With `OrmPersistenceConfig()`, generate the revision with `orm:migrations:diff`; with
  trusted browsers or codes by email, run `two-factor:clear-expired` on a schedule.
- **Environment** — `TWO_FACTOR_ENCRYPTION_KEY`, the base64url of 32 random bytes an app's secret
  is encrypted under; `TWO_FACTOR_THROTTLING_SECRET`, what the code counts are keyed with;
  `TWO_FACTOR_TRUSTED_DEVICE_SECRET`, what a trusted browser's cookie is hashed with, once trusted
  browsers are on; `TWO_FACTOR_EMAIL_SECRET`, what an emailed code is hashed with where it is
  stored, once codes by email are on — each secret 32 bytes at least, and each its own. Set them
  in `.env.local` or the deployment's environment, never in `.env`; each is read the first time
  the step needs it, and a missing or short one is named then.
- **Ignore** — nothing: this package writes no file into the project.
- **Remove** — `uv run xtr-recipes recipes:remove xtr-security-two-factor`, then undo the steps it
  printed: drop the `TwoFactorAuthenticatorConfig` and the `IS_AUTHENTICATED_2FA_IN_PROGRESS`
  and enrolment rules from `config/packages/security.py`, the pages, and the tables of a database
  persistence in a new revision; then `uv remove xtr-security-two-factor`.
- **Check** — `debug:bundles` lists `two_factor` as active, with `security` among the bundles it
  requires; `debug:firewall main` lists the firewall's `two_factor` authenticator and its
  `TwoFactorAccessListener` step at `-220`; `list two-factor` names the commands of the factors
  offered, with xtr-console installed.

## Kernel / bundle

```python
# app/config/bundles.py
from xtr_security_two_factor.bundle import TwoFactorBundle

BUNDLES = {TwoFactorBundle: {"all": True}}
```

`TwoFactorBundle` (`two_factor`) registers what every firewall's second step is built over, and
prepends the `two_factor` authenticator factory onto the security configuration: a firewall gains
the step by listing a `TwoFactorAuthenticatorConfig`. It requires the security, clock,
event-dispatcher and HTTP-kernel bundles, and brings the lock bundle along when its package is
installed — the counting of a firewall's codes then locks across processes. It builds and boots with
no configuration at all; its settings are in [Configure](#configure).

- **The providers** are every class declared with `as_two_factor_provider` and every service tagged
  `two_factor.provider`, in the order they were registered.
- **The conditions** are the built-in ones — the kind of token, the allow list, a first factor that
  proved several — then every service tagged `two_factor.condition` (`TWO_FACTOR_CONDITION_TAG`),
  which a service whose class derives from `TwoFactorConditionInterface` carries without being told.
- **Shared by every firewall:** the initiator, the pending token's factory, the decider, the factory
  of a first factor's context, `TwoFactorInProgressVoter`, the decoration of the trust resolver, and
  `PendingTokenRefreshListener` on the main dispatcher.
- **Each factor switched on, and only then:** with `totp`, the provider `totp`, `TotpEnrollment`,
  `TotpAuthenticatorInterface` and the encrypter of the secrets stored, `SecretEncrypterInterface`,
  refusing when first asked for without `encryption_keys`; with `backup_codes`,
  `BackupCodeManagerInterface`, the `PasswordHasherInterface` qualified `two_factor` it hashes
  with, and `CheckBackupCodeListener` on every firewall running the step.
  With `trusted_device`, `TrustedDeviceManagerInterface` — refusing when first asked for without
  a secret — `TrustedDeviceCondition` among the conditions, `TrustedDeviceCookieListener` on the
  main dispatcher, and `TrustedDeviceListener` on every firewall running the step.
  With `email`, the provider `email`, `EmailEnrollment`, `EmailCodeResender`, the
  `CodeGeneratorInterface` sending a code and the `EmailCodeHasher` hashing it — refusing when
  first used without `email.secret` — and `AuthCodeMailerInterface`: `MailerAuthCodeMailer` with
  the mailer bundle active, or the class `email.mailer` names; with `notify_factor_changes` too,
  `FactorChangeNoticeListener` on the main dispatcher.
- **The step's routes:** the `two_factor` and `two_factor_enrollment` route resources always, and
  their controllers per request, each answering `404` while its feature is off
  ([The step's routes](#the-steps-routes)).
- **The stores** the `persistence` names for the factors switched on, under their interfaces, and
  `CredentialsRevokerInterface` over them; with no `persistence`, stand-ins refusing when first
  asked for. A factor switched off has no store, no table, and no part in the revoker.
- **Refused as the application is built:** a firewall listing `TwoFactorAuthenticatorConfig` twice;
  one keeping no session; one counting its codes (`throttling`) with no `StorageInterface` service
  registered; one whose code form carries a forgery token (`enable_csrf`) no form login of the
  firewall carries — the security bundle checks a passport's forgery token only there; one whose
  security context another firewall reads (`context_key`) without running the step — there a
  pending sign-in would pass for a signed-in user — or running one setting `realm`,
  `multi_factor`, `pending_lifetime`, `post_only`, `enable_csrf` or `throttling` otherwise —
  each finishes a sign-in the other began; a store
  named under `persistence` that is not a registered service; a `CustomPersistenceConfig` naming
  no store for a factor switched on — `totp_credential_repository` with `totp`,
  `backup_code_repository` with `backup_codes`, `trusted_device_repository` with
  `trusted_device`, `email_credential_repository` and `email_auth_code_repository` with `email`;
  a database `persistence` with the orm bundle inactive; codes by email with neither the mailer
  bundle active nor `email.mailer`, with no `StorageInterface` service to count the codes sent
  in, or beside a firewall whose step counts no code (`throttling=None`) — the throttle is what
  bounds the guesses across the codes sent; and `enrollment.enabled` without
  `recency_requires_second_factor`.
- **The orm bundle is never brought along**, only probed: keeping the factors in a database is the
  application's choice, and listing the bundle would register connections for an application
  keeping them in memory. With it active, the tables of a database `persistence` join its
  connection's definitions.
- **Translated** when the translation bundle is active: the step's messages are read from the
  package's own catalogue, in the `two_factor` domain, and the application's translations directory
  overrides them.
- **Logged** when the logging bundle is active: an email the mailer could not send is reported to
  the application's `LoggerInterface`; without it, nothing is logged and nothing fails.

## Errors

Everything the package raises derives from `TwoFactorError`, itself a `SecurityError` (from
[xtr-security-core](../xtr-security-core)), so one `except SecurityError` catches it all. The ones
a user meets while a code is checked also derive from `AuthenticationError`: the firewall answers
those with the failure handler, where any other error would end the login as a server error. Their
public texts are keys of the `two_factor` translation domain, `TwoFactorError.TRANSLATION_DOMAIN`.

| Error | Bases | Raised when |
|---|---|---|
| `TwoFactorError` | `SecurityError` | The base of them all |
| `InvalidTwoFactorCodeError` | `AuthenticationError`, `TwoFactorError` | A wrong code — "The verification code is not valid." |
| `ReusedTwoFactorCodeError` | `AuthenticationError`, `TwoFactorError` | A code accepted before, submitted again — shown as a wrong code is, "The verification code is not valid.", so the answer tells nobody guessing which codes the user typed; the class and `TwoFactorCodeReusedEvent` keep the difference for the application |
| `ExpiredTwoFactorAuthenticationError` | `AuthenticationError`, `TwoFactorError` | A pending sign-in kept longer than it may be: the sign-in starts again |
| `TwoFactorProviderNotFoundError` | `AuthenticationError`, `TwoFactorError` | A code checked for a provider the application does not register; `provider_name`, and `%provider%` in its message data, name it |
| `TwoFactorProviderMethodMismatchError` | `AuthenticationError`, `TwoFactorError` | A code checked with a provider whose `get_authentication_method` returns another method than it was declared with — the step fails, the code unchecked; `provider_name`, `declared_method` and `actual_method`, and `%provider%`, `%declared_method%`, `%actual_method%` in its message data, name them |
| `UnknownTwoFactorProviderError` | `TwoFactorError`, `ValueError` | A provider name the pending token or the registry does not know |
| `TwoFactorProviderLogicError` | `TwoFactorError` | A provider completed before it was prepared: a mistake in the code driving the step |
| `UnexpectedTokenError` | `TwoFactorError` | A token that is not pending, where a pending one was expected |
| `InvalidConfigurationError` | `TwoFactorError`, `ValueError` | A setting only the application can supply, missing or unusable — the message names it |
| `InvalidArgumentError` | `TwoFactorError`, `ValueError` | A value the storage cannot keep as asked: backup codes of another user handed in as one user's, an instant with no time zone, a shipped model mapped by a second deployment of the process |
| `SecretDecryptionError` | `TwoFactorError` | A stored secret that does not decrypt: altered, cut short, or written under a key `encryption_keys` no longer holds — the message says which. While a code is checked it surfaces as the family's `AuthenticationServiceError` instead |
| `InvalidRecipientError` | `TwoFactorError`, `ValueError` | An address enrolled that is no email address — the enrolment route answers `422` `invalid_address` |
| `AuthCodeNotSentError` | `TwoFactorError` | The mailer's transport refused an email of the step. The step never lets it fail a request: it is logged and answered as a code that could not be sent ([Codes by email](#codes-by-email)); an `AuthCodeMailerInterface` of the application's own raises it for the same |

A code over the account's limit raises no error of this package: it is refused with the security
family's `TooManyLoginAttemptsAuthenticationError` (from `xtr_security_core.exception`), the very
error a throttled password raises, carrying the minutes to wait. Tell the two apart by the
authenticator the failure names: `LoginFailureEvent.get_authenticator()` is a
`TwoFactorAuthenticator` for a code. A forgery token nothing vouched for is refused as on any
login, with the family's `InvalidCsrfTokenError`.

## Security notes

- **A trusted browser is a risk decision.** NIST SP 800-63B-4 forbids a "remember my browser"
  cookie in place of an authenticator, except to reauthenticate at AAL2 within its 24-hour limit;
  a cookie is not an authenticator, and whoever copies it skips the second factor. So trusted
  browsers are off by default, last fourteen days when on — a lifetime of a day or less is the one
  compatible with AAL2 — and every trust is stored server-side, rotated on each use, ended by any
  change to the user's factors, and ignored while a sign-in is asked for afresh.
- **Codes by email are for low assurance.** NIST SP 800-63B-4 does not accept email as an
  out-of-band authenticator, and ASVS level 3 forbids it: the provider `email` is meant for
  low-assurance step-up and account recovery, never where a sign-in must reach those levels.
  Whoever reads the mailbox holds the factor, and `amr` says `otp` of it as of an app's code, so a
  relying party cannot tell the two apart.
- **`mfa` is taken at its word.** A first factor stating `mfa` skips the step and counts as
  having proved its second factor, whoever states it: write it from an authenticator of your own,
  or accept it in an identity provider's claim, only when several factors were really proven.
- **Not where the password is reset.** An application whose password reset is sent to the same
  mailbox must not offer codes by email: one inbox then yields the password and the code both.
- **`IS_AUTHENTICATED` is not a finished sign-in.** A pending sign-in satisfies `IS_AUTHENTICATED`,
  and `CurrentUser()` returns its user, on every route the firewall lets it reach — the
  `PUBLIC_ACCESS` ones and the step's own. Guard what matters with `IS_AUTHENTICATED_FULLY` or a
  role: a pending sign-in is granted neither. The step holds a pending sign-in to the
  `PUBLIC_ACCESS` paths, the paths whose rule asks `IS_AUTHENTICATED_2FA_IN_PROGRESS`, the check
  path and the logout; any other path — one asking `IS_AUTHENTICATED` included — sends it to the
  code form.
- **The pages a pending sign-in uses need a rule.** The login page `PUBLIC_ACCESS`, the code form
  and the check path `IS_AUTHENTICATED_2FA_IN_PROGRESS`. The bundle cannot see the rules while it
  builds, so a path left without one is held back with every other.
- **Enrolment pages behind `IS_AUTHENTICATED_FULLY`, and a recent second factor.** Confirming a
  new app or address replaces the one the user had, and issuing backup codes replaces every code:
  a page doing either on the word of a remembered or pending sign-in hands the account to whoever
  holds a password or a cookie. The step's enrolment routes ask more: a recent sign-in that proved
  a second factor where the user holds one, so neither a stolen session past its window nor a
  browser trusted to skip the step changes what protects the account; a sign-in that skipped its
  step by an allow list or a condition cannot manage factors at all. A page of the application's
  own asks the same of its sign-ins.
- **The step's routes trust a forgery token or exactly JSON.** A form, multipart or `text/plain`
  body is refused without a valid token; an `application/json` one is let through because no page
  of another site can send it without a CORS preflight. A CORS policy allowing credentials on
  `^/2fa` or `^/account/two-factor` takes that away.
- **Keep the session server-side.** Fresh backup codes wait in the session for the enrolment page
  for a minute: a session storage keeping its data in the cookie would hand them to the browser
  and to whatever logs it. The shipped storages keep it server-side; one of the application's own
  is server-side, or encrypted and signed.
- **A forgery token needs the form login's.** The security bundle checks a passport's forgery
  token on a firewall whose form login asks for one, so `enable_csrf=True` on the step is refused
  unless the firewall's `FormLoginConfig` has it too. Turn it on in both.
- **A logout is a form.** On a stateful firewall `LogoutConfig()` asks the logout for a forgery
  token, so another site cannot sign the user out — or out of a pending sign-in. Render it with
  `LogoutUrlGenerator.get_logout_form()` (or a link from `get_logout_path()`); a bare `/logout`
  is refused.
- **Backup codes stand in for any provider.** With `multi_factor=True` each provider owed can be
  answered with a backup code from the one list, so a sign-in through backup codes alone proves
  one factor however many were owed ([Backup codes](#backup-codes)).
- **A JSON login names its entry point.** Neither the JSON login nor the step answers a request
  nothing authenticated: beside each other they leave the firewall no entry point, and the build
  is refused when an access rule needs authentication. Set the firewall's `entry_point`.
- **Codes are counted, passwords too.** The step's throttling counts the codes per account; keep
  the firewall's `login_throttling` on as well, which counts the passwords — a first factor's
  success resets its per-account count, never the step's.
- **A backup code is spent when it is checked.** A login refused after the check — an account the
  post-check turns away — has used it up. An app's code is spent the same way: its time step is
  claimed when it is accepted.
- **Behind a proxy**, the address `ip_whitelist` and the throttling read is the connection's: have
  the server resolve the forwarded headers.

## Layout

```
xtr_security_two_factor/
├── authentication/                the trust resolver telling a pending sign-in from a finished one,
│                                  and the step's answers: finished, failed, still owed
│   └── token/                     the pending token, its interface, the factory creating it, and
│                                  the marks the step leaves on a token
├── authenticator/                 the authenticator checking a submitted code
│   └── passport/                  the code its passport carries, and the badge asking to trust
│                                  the browser
├── authorization/                 the voter and the decider of what a pending sign-in may reach
├── backup_code/                   backup codes: issued as hashes, told apart, spent once
├── bundle/                        the bundle and its configuration, and the configuration of a
│                                  firewall's second step and of its throttling
├── command/                       the console commands: a user's factors shown and forgotten,
│                                  backup codes issued, trusted browsers listed and forgotten, what
│                                  ended swept
├── condition/                     what keeps a second step from starting, and the registry asking
├── controller/                    the controllers of the step's routes: the resend, the status and
│                                  the enrolment of each factor, and what every one of them guards
├── decorator/                     as_two_factor_provider: a provider declared under its name, and
│                                  the markers handing a page what it renders: the code form, the
│                                  resend, the enrolment page
├── email/                         codes by email: the provider email, the enrolment of an address,
│                                  the code sent, hashed, counted and sent again, and the mailer
│                                  writing the emails, with the mailer extra
├── encryption/                    the encrypter keeping a second factor's secret unreadable where it
│                                  is stored
├── enrollment/                    what a user enrolled, as the enrolment page and route tell it
├── event/                         the events the second step announces
├── event_listener/                the listeners starting the step on a firewall's login, checking
│                                  and counting its codes — a backup code among them — and keeping
│                                  a pending sign-in across its user's reloads; the notice of a
│                                  change of the factors
├── exception/                     the errors, one family under one base
├── factory/                       the factory wiring a firewall's second step into the security bundle
├── firewall/                      the chain's step holding a pending sign-in to its paths, and the
│                                  answer to an access denied to it
├── ip_whitelist/                  the allow list of addresses a sign-in may skip the step from
├── model/                         what the second step keeps about a user's factors — each as a
│                                  contract, an abstract base and a shipped class — and what a user
│                                  class implements: the provider it prefers
├── persistence/                   the tables of a database persistence, with the orm extra
│   ├── mapping/                   the driver building and mapping them, and a mixin per model for
│   │                              the application's own classes
│   └── type/                      the column an instant is kept in, in UTC
├── provider/                      the provider contract, the registry, the initiator, the decider
│                                  and the preparation: what asks for it, what does it, what records it
├── recipe/                        what an application applying the package is given
├── repository/                    one contract per stored model, each race decided once
│   ├── in_memory/                 the repositories keeping everything in this process
│   └── orm/                       the repositories keeping it in a database, with the orm extra
├── routing/                       the endpoints of the step's routes, and the two resources
│                                  registering them
├── service/                       the revoker forgetting every factor of a user at once
├── totp/                          authenticator apps: the shape of their codes, the check of a code,
│                                  the otpauth:// URI, the enrolment and the provider totp
├── translations/                  the step's messages, in the two_factor domain
├── trusted_device/                trusted browsers: the manager, the generation of factors they are
│                                  bound to, and the cookie and the listener writing it
├── authentication_context*.py     the first factor's outcome, handed to what decides the step
└── two_factor_authentication_events.py   the names the events are dispatched under
```

## Upgrading

The package is new in 7.8: there is nothing to upgrade from. What changed in the security family
for it — a remembered login no longer fully authenticated, a sign-in still in progress answered
`login_required` by the OpenID Connect provider, `amr` in the ID token — is in
[Upgrading to 7.8](../../UPGRADING.md#to-78).

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-security-two-factor`; run the commands below from there. The
`python-xtr-security-two-factor` repository is a read-only copy, so send issues and pull requests
to the monorepo.

```sh
uv sync --all-packages --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest --cov
```

## License

MIT — see [LICENSE](LICENSE).

---
name: xtr-security-webauthn
description: How to sign users in with passkeys on an xtr security firewall with xtr-security-webauthn. Use when adding passkey or security-key sign-in, wiring WebauthnBundle, WebauthnConfig or WebauthnAuthenticatorConfig, choosing rp_id and allowed_origins, serving the options and check paths, registering, listing, renaming or removing passkeys through the webauthn_enrollment routes or PasskeyManagement, calling the Signal API, configuring decoys (fake_credentials_secret), options throttling, profiles (timeout, hints, user_verification), trust anchors and the hwk, swk and pop proof methods, keeping passkeys in memory, a database or the application's own stores, combining passkeys with xtr-security-two-factor (mfa, second_factor_required, FactorChangedEvent), reading amr in an ID token, remember-me with a security stamp, running the webauthn console commands, testing with a virtual authenticator, or fixing InvalidConfigurationError, unknown_credential or a generic Invalid credentials refusal.
---

# xtr-security-webauthn

A passkey is a key pair the user's device or password manager holds for one site. This package
runs the two WebAuthn ceremonies — registering a passkey for a signed-in user, signing in with
one — gives a firewall a passkey sign-in, and serves the routes a user manages passkeys through.

Firewalls, access rules, user providers and remember-me belong to the family: load the
`xtr-security` skill for those. The second step is `xtr-security-two-factor`.

## Quick reference

- List `WebauthnBundle` (`xtr_security_webauthn.bundle`); it brings the security family and the
  lock bundle. It builds and boots with no configuration; no firewall asks for a passkey until it
  lists `WebauthnAuthenticatorConfig()`.
- `WebauthnConfig(rp_id=env("WEBAUTHN_RP_ID"), persistence=..., fake_credentials_secret=env(...))`:
  the RP id is the site's domain; every `allowed_origins` entry lies under it.
- A firewall with `stateless=False` lists
  `WebauthnAuthenticatorConfig(options_throttling=OptionsThrottlingConfig(secret=env("WEBAUTHN_OPTIONS_THROTTLING_SECRET")))`.
  Defaults: options at `/login/passkey/options`, check at `/login/passkey/check`, both POST JSON.
- Register a `SessionStorageInterface` and a `StorageInterface` (xtr-rate-limiter) service.
- Access rules: `^/login/passkey` `PUBLIC_ACCESS`, `^/account/passkeys` `IS_AUTHENTICATED_FULLY`.
- `setup(app, kernel)` serves `config/routes/webauthn.py`, which includes
  `resources["webauthn_enrollment"]`.
- A sign-in ends in the ordinary `PostAuthenticationToken`; its proofs are `swk` / `hwk` /
  `pop`, `user`, and `mfa` when the user was verified.
- Three variables, the application's, none generated: `WEBAUTHN_RP_ID`,
  `WEBAUTHN_OPTIONS_THROTTLING_SECRET`, `WEBAUTHN_FAKE_CREDENTIALS_SECRET` (secrets 32 bytes at
  least, each its own).

## Give a firewall the passkey sign-in

```python
# app/config/packages/security.py
from xtr_dependency_injection import configure, env
from xtr_security.bundle import (
    AccessControlConfig,
    FirewallConfig,
    InMemoryUserProviderConfig,
    SecurityConfig,
)
from xtr_security_webauthn.bundle import OptionsThrottlingConfig, WebauthnAuthenticatorConfig


@configure
def security() -> SecurityConfig:
    return SecurityConfig(
        providers={"users": InMemoryUserProviderConfig(users={"ada": {"roles": ["ROLE_USER"]}})},
        access_control=(
            AccessControlConfig(path=r"^/login/passkey", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/account/passkeys", attribute="IS_AUTHENTICATED_FULLY"),
        ),
        firewalls={
            "main": FirewallConfig(
                pattern=r"^/",
                stateless=False,
                provider="users",
                authenticators=(
                    WebauthnAuthenticatorConfig(
                        options_throttling=OptionsThrottlingConfig(
                            secret=env("WEBAUTHN_OPTIONS_THROTTLING_SECRET"),
                        ),
                    ),
                ),
            ),
        },
    )
```

- `login_path=None` (default): an unauthenticated request is answered
  `401 {"error": "authentication_required"}`; a form login beside it stays the entry point. With
  `login_path` set beside a form login, name the firewall's `entry_point`.
- `identifier_normalizer` names a `UserIdentifierNormalizerInterface` class when the user
  provider folds case or trims: a typed username is looked up by the same rule.
- `user_verification=UserVerificationRequirement.REQUIRED` on a passkey-only firewall.
- `remember_me=False` (default): a passkey sign-in asks for no remember-me cookie.
- `default_target_path` (`"/"`) is the `target_path` a sign-in no page was kept for answers — a
  path opening with one `/` or an absolute `http(s)` URL, such as a single-page application's;
  `always_use_default_target_path=True` always names it. A kept page is named only when it is on
  the request's own origin.
- `success_answer` / `failure_answer` name the application's own answer classes, of any lifetime;
  a `success_answer` that ignores the kept page leaves it on the session.
- Every refusal on the check path is `401 {"error": "Invalid credentials."}`, save
  `unknown_credential` ([references/frontend.md](references/frontend.md)).

## Manage passkeys

Routes under `/account/passkeys`: `GET list`, `POST options`, `POST register`, `POST rename`,
`POST remove` — JSON only, `no-store`. The page renders from
`Annotated[PasskeyManagementContext, PasskeyManagement()]` (`xtr_security_webauthn.decorator`).
Guard, error codes, the last-passkey rule and moving routes:
[references/routes.md](references/routes.md).

## Ceremonies, proofs and decoys

Profiles (`CreationProfileConfig`, `RequestProfileConfig`), origins, trust anchors, the proof
methods and AAL, decoys and pending options: [references/ceremonies.md](references/ceremonies.md).

## Keep passkeys somewhere

`InMemoryPersistenceConfig()`, `OrmPersistenceConfig()` (the `orm` extra, the orm bundle, a
revision from `orm:migrations:diff`), or `CustomPersistenceConfig(...)`:
[references/storage.md](references/storage.md).

## Beside the second step

- A user-verified passkey proves `mfa`: two-factor skips the step and counts it as the second
  factor. A presence-only one owes the step: `pop` (or `swk`), `user`, `otp` — no `mfa`.
- A sign-in that proved no second factor changes no passkey of a user holding one in the realm —
  `403 second_factor_required` — even on a firewall without the step. Give the passkey firewall
  the step's `realm`.
- Registrations and removals are announced on `FactorChangedEvent` (`xtr_security_http.event`)
  by the services storing them — `PasskeyRegistration`, `PasskeyInventory`, the revoker — so the
  routes, the console commands and your own pages all announce; a revoker you name in
  `persistence.credentials_revoker` must announce too. Two-factor's email notice hears it.
  Without it, listen yourself and tell the user.
- An application's own `FactorChangeGuardInterface` is a factory registered in its bundle's
  `load_extension` — never in `process`, never an alias.

## Commands

`webauthn:credentials:list <realm> <user>`, `webauthn:credentials:remove <realm> <user> <id>`
(removes the last one too, warning), `webauthn:disable <realm> <user>` (prints the handle and a
Signal API warning first). Registered with the console bundle active. Both removals go through the
same services as the routes and announce `FactorChangedEvent`.

In `dev` alone (registered only there, and each refuses any other environment and an empty
`rp_id` before reading anything): `webauthn:dev:register <user>` stores a virtual
authenticator's P-256 passkey and keeps its key in `var/dev/passkeys/<user>-<id hex>.json`
(`0600`, never printed); `webauthn:dev:assert <user> --options <file|->` (`--realm`, `--origin`,
`--no-uv`) prints the check path's whole answer as JSON. Loop: `curl` the options path → pipe to
`webauthn:dev:assert ada --options -` → `curl -d @-` the check path, one cookie jar.

## Testing

```python
import httpx
from fastapi import FastAPI
from xtr_clock import ClockInterface, MockClock
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup
from xtr_http_kernel.testing import override_services

from xtr_security_webauthn.bundle import WebauthnBundle
from xtr_security_webauthn.repository import (
    CredentialRecordRepositoryInterface,
    PublicKeyCredentialUserEntityRepositoryInterface,
    in_memory,
)


async def test_a_passkey_signs_in() -> None:
    records = in_memory.CredentialRecordRepository()
    entities = in_memory.PublicKeyCredentialUserEntityRepository()
    app = FastAPI()
    # "app" is the application's package, its firewall listing WebauthnAuthenticatorConfig.
    setup(app, Kernel("app", env="test", bundles={WebauthnBundle: {"all": True}}))
    overrides = {
        ClockInterface: MockClock(),
        CredentialRecordRepositoryInterface: records,
        in_memory.CredentialRecordRepository: records,
        PublicKeyCredentialUserEntityRepositoryInterface: entities,
        in_memory.PublicKeyCredentialUserEntityRepository: entities,
    }
    with override_services(app, overrides):
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app)
            async with httpx.AsyncClient(
                transport=transport, base_url="https://testserver"
            ) as browser:
                options = (await browser.post("/login/passkey/options", json={})).json()
                ...  # sign options["challenge"] with a virtual authenticator, post to the check path
```

- Serve over `https://testserver` with `rp_id="testserver"`: the default origin is
  `https://<rp_id>`.
- A virtual authenticator on `cryptography` (P-256) answers both ceremonies: client data JSON,
  authenticator data (`sha256(rp_id) || flags || count`), a `none` attestation, a signature over
  `authenticatorData || sha256(clientDataJSON)`.
- Freeze a `MockClock` (override `ClockInterface`) to move past a `timeout` or the recency window.
- Use `InMemoryPersistenceConfig()` and hand the stores in with `override_services`.
- Every bundle test suite calls `assert_zero_config(WebauthnBundle)`.

## Use in an application

1. **Install** — `uv add xtr-security-webauthn` (`[orm]` for a database); xtr-console for the
   commands, xtr-cache for options in a cache pool.
2. **Recipe** — `uv run xtr-recipes recipes:sync` lists `WebauthnBundle`, writes
   `config/packages/webauthn.py` and `config/routes/webauthn.py`, and adds the three variables to
   `.env` with no value. It prints the rest.
3. **Activate** — `WebauthnBundle: {"all": True}` in `BUNDLES`; call `setup(app, kernel)`.
4. **Brings along** — the security, clock, event dispatcher, HTTP kernel and lock bundles; the
   cache bundle where xtr-cache is installed. Orm, console and logging are probed.
5. **Configure** — the firewall's `WebauthnAuthenticatorConfig` with its throttling secret, a
   `StorageInterface` service, the access rules, the identifier rule, a `FactorChangedEvent`
   listener without two-factor's email, the page; with a database, the revision.
6. **Environment** — `WEBAUTHN_RP_ID`; the two secrets in `.env.local` or the deployment's
   environment.
7. **Ignore** — nothing of its own: the dev commands write under `var/dev/passkeys/`, which the
   console's recipe already ignores.
8. **Remove** — `uv run xtr-recipes recipes:remove xtr-security-webauthn`, undo the printed steps,
   `uv remove xtr-security-webauthn`.
9. **Check** — `debug:bundles` shows `webauthn` active; `debug:firewall main` shows the passkey
   authenticator as entry point and `AssertionOptionsListener` at `0`; `list webauthn` shows the
   passkey commands, with xtr-console installed.

## Errors

Import from `xtr_security_webauthn.exception`; every one derives from `WebauthnError`.

| Error | Raised when |
| --- | --- |
| `InvalidConfigurationError` | a setting missing or unusable — the RP id, a secret, a `default_target_path` no redirect can carry, an origin outside the RP id, a database without the orm bundle, options counted with no `StorageInterface`, session options on a stateless firewall; the message names it |
| `AuthenticatorResponseVerificationError` | a response failed a ceremony step — the browser sees the generic message |
| `UnknownCredentialError` | no passkey for the id — `unknown_credential` in a usernameless sign-in |
| `InvalidDataError` | a malformed credential, an option out of range, a label breaking the rules |
| `CredentialAlreadyRegisteredError` / `RegistrationConflictError` | `409` on registration |
| `CounterError`, `InvalidUserHandleError`, `AttestationStatementError`, `UnsupportedFeatureError` | a ceremony step refused it |

## Do not

- Do not let the request's `Host` decide an origin, nor list an origin outside the RP id.
- Do not allow CORS with credentials on the options path, the check path or `^/account/passkeys`.
- Do not generate, commit or share the secrets; never the decoys' secret as the throttling one.
- Do not drop an old `fake_credentials_secret` from the tuple: rotate on exposure only.
- Do not point two credential stores at one RP id; set `signal_unknown_credentials=False` where
  you must.
- Do not claim AAL3 from `hwk` alone, nor treat a presence-only passkey as two factors.
- Do not turn `remember_me` on without a security stamp changed on `FactorChangedEvent`.
- Do not keep pending options in the session on a stateless firewall or several workers; use
  `CacheOptionsStorageConfig()` with shared stores.

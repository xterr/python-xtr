<div align="center">

# xtr-security-webauthn

**Passkeys and security keys for xtr security: the WebAuthn registration and sign-in ceremonies, a passkey authenticator for firewalls, and the stores its credentials are kept in.**

<img alt="python 3.14+" src="https://img.shields.io/badge/python-%E2%89%A5%203.14-3776AB?logo=python&logoColor=white">
<img alt="typed" src="https://img.shields.io/badge/typed-ty%20%2B%20basedpyright-1f6feb">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">

</div>

---

## Why?

A password is a secret the user types, and anything typed can be phished, reused or leaked. A
passkey is a key pair the user's device or password manager holds: the private half never leaves
it, and the browser signs only for the site the key was made for. The
[security family](../xtr-security) signs a user in with a password, a token or an OpenID Connect
login; this package adds the passkey, through the two ceremonies of the W3C WebAuthn
recommendation (Level 3) — registering a passkey for a signed-in user, and signing in with one.

Every step of both ceremonies is a class of its own, checked in the order the recommendation
gives; CBOR, COSE keys and the attestation formats are read by
[python-fido2](https://github.com/Yubico/python-fido2), kept behind one private module, so
everything the package hands out is its own typed value.

## Install

```sh
uv add xtr-security-webauthn
```

With the `orm` extra to keep passkeys in a database: `uv add "xtr-security-webauthn[orm]"`.

## Quick start

An application on [xtr-dependency-injection](../xtr-dependency-injection) served by
[xtr-http-kernel](../xtr-http-kernel): one firewall signing users in with a passkey, and the routes
a signed-in user manages passkeys through.

### 1. List the bundle

```sh
uv run xtr-recipes recipes:add xtr-security-webauthn
```

The recipe lists `WebauthnBundle`, writes `config/packages/webauthn.py` and
`config/routes/webauthn.py`, and adds the three variables of
[Use in an application](#use-in-an-application) to `.env` with no value.

### 2. Name the relying party and where passkeys live

```python
# app/config/packages/webauthn.py
from xtr_dependency_injection import configure, env
from xtr_security_webauthn.bundle import InMemoryPersistenceConfig, WebauthnConfig


@configure
def webauthn() -> WebauthnConfig:
    return WebauthnConfig(
        rp_id=env("WEBAUTHN_RP_ID"),  # the site's domain: "shop.example.com"
        rp_name="Shop",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret=env("WEBAUTHN_FAKE_CREDENTIALS_SECRET"),
    )
```

### 3. Give a firewall the passkey sign-in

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

A script posts `{}` — or `{"username": "ada"}` — to `/login/passkey/options`, hands the
answer to the browser, and posts the browser's credential to `/login/passkey/check`
([Frontend](#frontend)).

### 4. Register the two stores the firewall needs

```python
# app/services.py
from xtr_dependency_injection import as_service
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface


@as_service
def session_storage() -> SessionStorageInterface:
    """Keep the sessions — the pending ceremonies among them."""
    return MemorySessionStorage()


@as_service
def rate_limiter_storage() -> StorageInterface:
    """Count each client's requests for options."""
    return InMemoryStorage()
```

### 5. Serve the routes and the page

`setup(app, kernel)` serves the routes file the recipe wrote — registration, list, rename and
removal under `/account/passkeys`. The application renders its own page at `/account/passkeys`
from what [the page marker](#the-page) gives it, and a script on it calls the routes.

## Configure

### One firewall's sign-in: `WebauthnAuthenticatorConfig`

| Field | Default | What it does |
|---|---|---|
| `options_path` | `/login/passkey/options` | where a sign-in's options are asked for (POST, JSON) |
| `check_path` | `/login/passkey/check` | where the browser's credential is posted (POST, JSON) |
| `login_path` | `None` | the page an unauthenticated request is sent to; `None` answers it `401 {"error": "authentication_required"}` |
| `request_profile` / `creation_profile` | `"default"` | the profiles of `WebauthnConfig` this firewall's sign-ins and registrations are made of |
| `user_verification` | `None` | over the request profile's — `UserVerificationRequirement.REQUIRED` on a passkey-only firewall ([assurance](#proof-methods-and-assurance)) |
| `realm` | `"default"` | the realm the firewall's passkeys are kept under — the second step's realm, beside two-factor |
| `identifier_normalizer` | `None` | a `UserIdentifierNormalizerInterface` class: the user provider's own rule — folding case, trimming — applied to a typed username |
| `remember_me` | `False` | whether a passkey sign-in may ask the firewall's remember-me for a cookie ([Remember me](#remember-me)) |
| `options_throttling` | `OptionsThrottlingConfig()` | how each client's requests for options are counted; `None` counts none |
| `default_target_path` | `"/"` | the `target_path` the JSON answer names when no page was kept for the sign-in — a path opening with one `/`, or an absolute `http(s)` URL such as the single-page application's; anything else fails the build, or, read from the environment, every request through the firewall |
| `always_use_default_target_path` | `False` | the JSON answer always names `default_target_path` |
| `success_answer` / `failure_answer` | `None` | the application's own answer classes, of any lifetime, answered through the family's wrappers; `None` answers in JSON |

The options and check paths may not overlap, and a firewall lists `WebauthnAuthenticatorConfig`
once.

`OptionsThrottlingConfig(secret=None, limit=60, interval="1 minute")` counts both options
endpoints — a sign-in's and a registration's — in one count per client: an IPv4 address, or an
IPv6 client's /64 (an IPv4-mapped address reads as its IPv4). The client is counted under an HMAC
keyed with `secret`, so the storage holds no address. The secret is checked at the first request —
at least 32 bytes, and none of `fake_credentials_secret` — never generated. Counting needs a
registered `StorageInterface` (xtr-rate-limiter): without one the build is refused, naming
`options_throttling`. Sixty a minute leaves room for a login page offering conditional mediation,
which asks for options on every load, behind a shared NAT or a /64. The count is per address as
the server reports it: behind a reverse proxy, configure the server to report the real client
address (trusted proxies), or every client counts as one.

### The bundle: `WebauthnConfig`

| Field | Default | What it does |
|---|---|---|
| `rp_id` | `""` | the relying party id — the site's domain; checked where a ceremony first needs it |
| `rp_name` | `""` | the name a browser shows; the id when empty |
| `allowed_origins` | `()` | the origins a ceremony may run on, each under the RP id and https (`http://localhost` for a `localhost` RP id); empty allows `https://<rp_id>`, and `http://localhost[:port]` for `localhost` |
| `allow_subdomains` | `False` | whether an origin below the RP id passes |
| `top_origin_validator` | `None` | a `TopOriginValidatorInterface` class accepting the page a cross-origin ceremony is embedded in; `None` refuses every one |
| `trust_anchors` | `()` | root or intermediate certificates, DER, an attestation is trusted under ([assurance](#proof-methods-and-assurance)) |
| `creation_profiles` / `request_profiles` | `{"default": ...}` | the profiles options are made of, by name |
| `persistence` | `None` | `OrmPersistenceConfig()`, `InMemoryPersistenceConfig()` or `CustomPersistenceConfig(...)`; unset, every store refuses when first asked, naming the setting ([Storage](#storage)) |
| `credential_record` / `user_entity` | the shipped classes | `CredentialRecordConfig(classname=...)`, `UserEntityConfig(classname=...)` |
| `options_storage` | `SessionOptionsStorageConfig()` | where pending options wait: the session, or `CacheOptionsStorageConfig(lock_ttl=30.0)` ([Pending ceremonies](#pending-ceremonies)) |
| `counter_checker` | `None` | a `CounterCheckerInterface` class; `None` refuses a signature counter that did not rise |
| `fake_credentials_secret` | `None` | the decoys' secret, or a tuple: the first makes them, every one recognises them ([Decoys](#decoys)) |
| `signal_unknown_credentials` | `True` | whether an unknown passkey is named back for the Signal API ([Signal API](#signal-api)) |
| `aaguid_name_provider` | `None` | an `AaguidNameProviderInterface` class naming authenticator models in the list |
| `alternative_sign_in_checker` | `None` | an `AlternativeSignInCheckerInterface` class; `None` is `PasswordAlternativeSignInChecker` |

A setting naming a class names one the bundle registers: the container builds it from its
constructor. An allowed origin whose host is not the RP id — or, with `allow_subdomains`, below
it — is refused: at build when both are written in, and where the ceremony is first built when
the RP id is read from the environment. Origins come from configuration only: the request's
`Host` never decides one.

### The profiles

`CreationProfileConfig` and `RequestProfileConfig`, from `xtr_security_webauthn.options`:

| Field | Creation default | Request default |
|---|---|---|
| `challenge_length` | `32` (at least 16) | `32` |
| `timeout` | `300000` ms (30000 to 600000) | `300000` ms |
| `user_verification` | `preferred` | `preferred` |
| `resident_key` | `required` | — |
| `attestation` | `none` | — |
| `algorithms` | `(-8, -7, -257)` — EdDSA, ES256, RS256 | — |
| `authenticator_attachment` | `None` | — |
| `hints` | `()` | `()` |

`hints` takes `PublicKeyCredentialHint` values — `security-key`, `client-device`, `hybrid` —
in the order the browser should prefer them. The `timeout` is also how long the pending options
live: 300 seconds is the low end of the range WebAuthn Level 3 recommends, long enough for a
fingerprint or a PIN. RSA over SHA-1 (`-65535`, RS1) cannot be offered, and a key of it is
refused at registration. `credProps` is always asked for, and whether the passkey is discoverable
is stored as the browser reported it.

## Signing in

The firewall answers two paths of its own, before its access rules:

- **`options_path`** takes `{}` — a usernameless sign-in, where the authenticator offers the
  passkeys it holds, conditional mediation among them — or `{"username": "..."}` — a
  username-first one. It answers the options as WebAuthn's JSON, `Cache-Control: no-store`,
  and keeps them for the answer: `400 {"error": "invalid_request"}` for a body that is not
  exactly `application/json`, `429 {"error": "too_many_requests", "retry_after": n}` with
  `Retry-After` past the count.
- **`check_path`** takes the browser's credential, as `PublicKeyCredential.toJSON()` writes it,
  exactly `application/json` and 64 KiB at most. A sign-in answers
  `200 {"status": "signed_in", "target_path": "..."}`; every refusal answers
  `401 {"error": "Invalid credentials."}` — the family's one message — save one: an unknown
  passkey in a usernameless sign-in ([Signal API](#signal-api)). `target_path` is the page the
  firewall kept for the return trip — removed as it is named, and only when it is on the
  request's own origin — or `default_target_path`. A `success_answer` answers instead, handed
  the target settings and the firewall's name through the family's wrapper, and finds the kept
  page still there: the family's `DefaultAuthenticationSuccessHandler` follows it, and an answer
  of the application's own that follows it checks it with `is_same_origin` from
  `xtr_security_http.util` and removes it.

A body posted as `multipart/form-data` is parsed by the framework before the firewall's
listeners run, so a malformed one is answered there — the exact-JSON check never sees it.

A username-first answer never asks the user provider: the username is normalised by the
firewall's `identifier_normalizer`, the user's passkeys are looked up, and an unknown user, a
password-only user and a user whose passkeys were all removed are answered alike — with decoys.
It lists every passkey a known user holds, which tells anyone holding the username their
credential ids; usernameless is the default a page should offer.

The sign-in ends in the family's ordinary `PostAuthenticationToken`, carrying what the
assertion proved as [attributes](#token-attributes-and-voters) and the
[proof methods](#proof-methods-and-assurance) it earned. A refusal reaches `LoginFailureEvent`
and the log — the step that refused, the credential id masked — never the browser.

With `login_path` unset the authenticator answers a request nothing authenticated with
`401 {"error": "authentication_required"}`, and a form login on the same firewall stays its
entry point. With `login_path` set it redirects there, and beside a form login the firewall has
two such entry points: name the one to use in its `entry_point`.

## Decoys

A username-first answer for a username holding no passkey here carries decoys: one to five ids
(most accounts hold one or two passkeys, a few up to five), stable per username, random-looking
to anyone without `fake_credentials_secret`, and recognised by the server from the id alone.
They imitate the common credential-id shapes only — 16, 20, 32 or 64 bytes, the transports
following the length — and an id of any other length is simply never a decoy.

- A decoy posted to the check path gets the generic answer, against any options: no decoy can be
  told from a real passkey by its answer.
- Every refusal of an id on the check path does the same work before answering: one record
  lookup, one user-handle lookup, one signature check — a key no signature verifies against
  standing in for a decoy or an unknown id — so the work done does not tell a decoy from a real
  id. The tests count those operations; they do not time them.
  id. The work is equal in count, not in time: a real record may hold a key algorithm other
  than the ES256 dummy key's — Ed25519 or RS256 — whose signature check takes a different
  time. The tests count those operations; they do not time them.
- An account holding more than five passkeys stands out from the decoys. That is accepted rather
  than padding real answers.
- `fake_credentials_secret` takes a tuple: the first secret makes decoys, every one recognises
  them. Rotate on exposure only, the new secret first and the old ones kept after it: a rotation
  changes every username's decoys while real ids stay, and dropping an old secret lets a decoy
  someone kept be answered `unknown_credential` against any usernameless sign-in, for as long as
  they keep it. Each secret is at least 32 bytes, read at first use, never generated, and never
  one of the options counts' secrets.

## Routes

The `webauthn_enrollment` resource holds the routes a signed-in user manages passkeys through.
The recipe's routes file includes it; `setup(app, kernel)` serves it.

| Method and default path | Name | Does |
|---|---|---|
| `GET /account/passkeys/list` | `webauthn_passkey_list` | the user's passkeys, and the [signal](#signal-api) block |
| `POST /account/passkeys/options` | `webauthn_registration_options` | the options registering a passkey |
| `POST /account/passkeys/register` | `webauthn_registration_result` | `{"credential": ..., "label"?: ...}`: checks and stores it, `201 {"status": "registered", "passkey": {...}}` |
| `POST /account/passkeys/rename` | `webauthn_passkey_rename` | `{"credential_id", "label"}`: `{"status": "renamed"}` |
| `POST /account/passkeys/remove` | `webauthn_passkey_remove` | `{"credential_id"}`: `{"status": "removed", "last_passkey": bool}` |

None is served at `/account/passkeys` itself, where the application's page goes. Every answer is
JSON with `Cache-Control: no-store`. A refusal is `{"error": code, "message": generic English}`:

| Status | Codes |
|---|---|
| 400 | `invalid_request` |
| 403 | `invalid_csrf_token`, `reauthentication_required`, `second_factor_required` |
| 404 | `credential_not_found` — another user's passkey and an unknown one alike |
| 409 | `registration_conflict`, `credential_already_registered`, `last_sign_in_method` |
| 422 | `invalid_credential` — every failed step of a registration, one message — `invalid_label` |
| 429 | `too_many_requests`, with `retry_after` and `Retry-After` |

A listed passkey is `id` (base64url), `label`, `created_at`, `last_used_at`, `aaguid`,
`provider_name`, `syncable` (backup eligible), `synced` (backed up), `transports` and `current`
(the passkey this sign-in used) — never its key, its counter or its attestation. A label is
NFC-normalised, trimmed, 1 to 64 characters, with no control or formatting character (no bidi
override, no zero-width character).

### The guard

Every route checks, in this order:

1. the firewall serving the request signs users in with a passkey, else `404` as a server without
   the route;
2. the sign-in is finished — not pending, not remembered — else the firewall's own denial;
3. the request is exactly `application/json` — a ceremony needs a script, and no foreign form can
   send that — else `403 invalid_csrf_token`;
4. the family's `FactorChangeGuardInterface` finds the sign-in may change the user's factors in
   the firewall's realm: `second_factor_required` when the user holds a second factor the sign-in
   did not prove; `reauthentication_required` when it is no longer recent, the session marked so a
   trusted browser does not skip the step at the next sign-in.

The list asks the first two only. With [xtr-security-two-factor](../xtr-security-two-factor)
active its `TwoFactorChangeGuard` answers step 4; without it, a `RecencyFactorChangeGuard` over
the trust resolver's recency does. A factor held in the realm demands its proof even on a
firewall that runs no second step: manage passkeys on a firewall where the step runs.
With two-factor, set its `recency_requires_second_factor=True` and the passkey firewall's `realm`
to the step's, so a passkey change is weighed by the same rule as the step's own enrolment.

A registration's options are bound to the signed-in user and the firewall: a response answering
options another user asked for is `422 invalid_credential`, with nothing said of why. A user's
first registration stores their entity first; two first registrations at once store one, the
other answered `409 registration_conflict`.

### The last passkey

Removing a user's last passkey asks the `AlternativeSignInCheckerInterface` whether the user
signs in some other way. The default, `PasswordAlternativeSignInChecker`, answers whether the
user carries a non-empty password; name a class of your own in `alternative_sign_in_checker`
when users sign in by a login link or an identity provider. A user with no other way in keeps the
passkey, `409 last_sign_in_method`; one with a password loses it, `"last_passkey": true`, for
the page to warn.

The default answers a non-empty password: where the application stores an unusable marker instead
of a password — a `!` for an account that signs in by a link or an identity provider — name a
checker of your own that tells a usable password from such a marker, or the last passkey of a user
with no usable password would be removed.

The count and the removal run under the xtr-lock key `webauthn:user:<handle>`, so two removals at
once never leave a password-less user without a way in. The lock spans processes only with a
shared lock store: on several workers, configure the lock bundle with one (Redis).

A removal drops the session's pending ceremonies, removes the record, announces the family's
`FactorChangedEvent` then `CredentialRecordRemovedEvent`, and every session signed in
with the passkey — this one included — is signed out at its next request. The user's entity stays,
so a passkey registered again replaces the authenticator's old one.

### Moving, filtering and replacing routes

The routes file is the application's: include the resource under a prefix
(`app.include_router(resources["webauthn_enrollment"], prefix="/settings")`), or filter its
routes by name before including it — and move the access rule with them. A controller type
(`PasskeyController`, `PasskeyRegistrationController`) the application registers itself replaces
the bundle's. The services behind the routes stay public for pages of the application's own:
`PasskeyRegistration` (`begin`, `finish`) and `PasskeyInventory` (`listing`, `rename`, `remove`),
from `xtr_security_webauthn.enrollment`.

### The page

The route rendering the application's page takes
`Annotated[PasskeyManagementContext, PasskeyManagement()]` (`xtr_security_webauthn.decorator`):
the passkeys as the list answers them, the signal block, and where each route is mounted, by its
default name — found by the endpoint it calls, so a moved route is found where it is, and one no
routes file includes is `None`. The page is answered `no-store`.

```python
from typing import Annotated

from xtr_security_webauthn.decorator import PasskeyManagement, PasskeyManagementContext


@router.get("/account/passkeys")
async def passkeys(
    context: Annotated[PasskeyManagementContext, PasskeyManagement()],
) -> dict[str, object]:
    return {"passkeys": list(context.passkeys), "signal": context.signal, "paths": context.paths}
```

A `provider_name` comes only from the application's `AaguidNameProviderInterface` — an async
`name_of(aaguid) -> str | None` — named in `aaguid_name_provider`; no AAGUID dataset ships.

## Changing what protects an account

Every package changing a user's factors asks one guard:
`FactorChangeGuardInterface` (`xtr_security_http.authentication`). Two-factor registers its own
in `load_extension`; this bundle registers the recency fallback in `process`, only where nothing
else registered one. An application's own guard is a factory returning
`FactorChangeGuardInterface`, registered from its bundle's `load_extension` — never in
`process`, where it would clash with the fallback, and never as an alias: a definition under
the interface outranks the bundle's alias, a second alias is refused.

Each registration and removal — never a rename — is announced on the family's
`FactorChangedEvent(user, realm, "passkey", "enrolled" | "removed")`, once stored. The services
storing the change announce it — `PasskeyRegistration.finish`, `PasskeyInventory.remove` and the
`CredentialsRevokerInterface` — so every entry point inherits it: the routes, the console commands
and a page of the application's own alike. A revoker the application names in
`persistence.credentials_revoker` announces too, once a user lost at least one passkey. With
two-factor's codes by email on and `notify_factor_changes`, the user's confirmed address in the
same realm is mailed a notice. Without it, subscribe to the event and tell the user yourself:
NIST SP 800-63B-4 asks that a subscriber be told when an authenticator is bound or removed.

```python
from xtr_dependency_injection import Injected
from xtr_event_dispatcher import as_event_listener
from xtr_security_http.event import FactorChangedEvent


@as_event_listener()  # Notices: the application's own service sending a message
async def tell_the_user(event: FactorChangedEvent, notices: Injected[Notices]) -> None:
    """Tell the user a passkey was added to or removed from their account."""
    await notices.send(event.get_user(), event.get_kind(), event.get_change())
```

The same listener is where a security stamp changes ([Remember me](#remember-me)).

## Signal API

WebAuthn's Signal API lets a page tell the browser which passkeys still stand, so a removed
passkey stops being offered. The list's `signal` block carries what the calls take — `rp_id`,
`user_id` (the handle, base64url), `name`, `display_name` (derived from the signed-in user now)
and `all_accepted_credential_ids` — and the check path names an unknown passkey back.

```javascript
// After a sign-in refused as unknown_credential: forget that passkey.
async function forgetUnknown(answer, rpId) {
  if (answer.error === "unknown_credential" && PublicKeyCredential.signalUnknownCredential) {
    await PublicKeyCredential.signalUnknownCredential({ rpId, credentialId: answer.credential_id });
  }
}

// After a removal, from the list's signal block: drop every passkey no longer accepted.
async function signalAccepted(signal) {
  if (PublicKeyCredential.signalAllAcceptedCredentials) {
    await PublicKeyCredential.signalAllAcceptedCredentials({
      rpId: signal.rp_id,
      userId: signal.user_id,
      allAcceptedCredentialIds: signal.all_accepted_credential_ids,
    });
  }
}

// After the user's name changed: show the current one beside their passkeys.
async function signalDetails(signal) {
  if (PublicKeyCredential.signalCurrentUserDetails) {
    await PublicKeyCredential.signalCurrentUserDetails({
      rpId: signal.rp_id,
      userId: signal.user_id,
      name: signal.name,
      displayName: signal.display_name,
    });
  }
}
```

- `unknown_credential` — `401 {"error": "unknown_credential", "credential_id": "..."}` — is
  answered only in a usernameless sign-in, for an id the store lacks that is no decoy, after the
  same work every refusal does; `signal_unknown_credentials=False` answers it generically too.
- Keep **one credential store per RP id**: two stores answering one RP id — two applications, two
  persistences — would each tell the browser to drop the other's passkeys. Where that cannot be
  helped, set `signal_unknown_credentials=False`.
- Before an administrator disables a user, signal an empty accepted list for them where they can
  still reach a page: after `webauthn:disable` the handle is gone, and the command prints it for
  an application that keeps it to signal later.
- A user class implementing `WebauthnDisplayNameInterface` (`get_webauthn_display_name()`)
  names itself to the browser; otherwise the identifier is shown. One implementing
  `WebauthnNameInterface` (`get_webauthn_name()`) gives the username line the passkey picker
  shows — for an identifier no person recognises; a blank one, or none, shows the identifier.

## Proof methods and assurance

A passkey sign-in records the methods it proved on the token — the ID token's `amr`, through
[xtr-security-openid-connect-server](../xtr-security-openid-connect-server) — read off what the
registration stored, so a sign-in verifies nothing again:

| The passkey | Records |
|---|---|
| backup eligible (BE set) — it may be synced | `swk` — a software-secured key |
| device-bound (BE unset), its registration's basic attestation chaining to a configured trust anchor | `hwk` — a hardware-secured key |
| device-bound, any other attestation | `pop` — proof of possession of a key, hardware or software left open |
| every passkey | `user` — the user was present |
| the authenticator verified its user (a PIN, a fingerprint, a face) | `mfa` |

RFC 8176 defines `hwk` as a hardware-secured key, which only a trusted attestation shows: without
one a software authenticator may report BE unset. `pop` is the IANA method OpenID Connect EAP ACR
Values 1.0 registered for exactly that case. To earn `hwk`, ask `attestation="direct"` in the
creation profile and configure the makers' certificates in `trust_anchors` — a root, or an
intermediate certificate trusted as itself. Only a `basic` attestation is trusted in this
version: `tpm` (an attestation authority's) and `apple` (an anonymising one's) are accepted and
never trusted, so they prove `pop` or `swk`.

What a sign-in is worth, under NIST SP 800-63B-4 (Appendix B):

- A user-verified passkey, synced or not, is a multi-factor cryptographic authenticator: **AAL2**.
- `hwk` alone never justifies **AAL3**: that also asks for a non-exportable key and verifier
  impersonation resistance, which the deployment must establish itself.
- A presence-only passkey without a second factor is **AAL1**. On a firewall signing users in
  with a passkey alone, consider `user_verification=UserVerificationRequirement.REQUIRED`.

A sign-in recording `mfa` counts as having proved the second factor beside two-factor
([below](#beside-the-second-step)).

## Token attributes and voters

The token carries, under `WebauthnTokenAttributes` (`xtr_security_webauthn.authentication.token`),
plain JSON values the session keeps: `webauthn_credential_id` (base64url),
`webauthn_user_present`, `webauthn_user_verified`, `webauthn_backup_eligible` and
`webauthn_backup_state`. Two voters read them: `IS_USER_PRESENT` and `IS_USER_VERIFIED` — an
access rule or `is_granted` asking `IS_USER_VERIFIED` is granted after a user-verified passkey
sign-in, and denied to any other token: a password's, a remembered one, a pending second step.

## Beside the second step

With [xtr-security-two-factor](../xtr-security-two-factor), a passkey is a first factor:

- A user-verified passkey proved several factors (`mfa`): the step is skipped, and the sign-in
  counts as having proved the second factor wherever factors change — the step's own routes
  included.
- A presence-only passkey owes the step: after the code, the token records `pop` (or `swk`),
  `user` and `otp` — two possession methods and a present user, so no `mfa` — and keeps its
  WebAuthn attributes.
- A sign-in that proved no second factor changes no passkey of a user holding one in the realm —
  `403 second_factor_required` — even on a firewall running no step.
- Registering and removing a passkey mails a notice where the user confirmed an address and
  `notify_factor_changes` is on; renaming does not.

Set the passkey firewall's `realm` to the step's.

## Remember me

A passkey sign-in asks for no remember-me cookie unless its firewall's
`WebauthnAuthenticatorConfig` says `remember_me=True` — whatever the request asks. With it on,
the firewall's `RememberMeConfig` decides as for any sign-in, and the cookie names the user, not
the passkey: removing the passkey does not end the remembered sign-in, which the session check
cannot see. List a property of the user in remember-me's `signature_properties` — a security
stamp — and change it in a `FactorChangedEvent` listener: the cookie's signature then no longer
matches, and the cookie is retired.

## Account recovery

- Register at least two passkeys: the page warns when `last_passkey` comes back `true`.
- A password-less user needs a way back the application owns — a recovery email, an
  administrator with `webauthn:credentials:remove` or `webauthn:disable`.
- Removing a passkey ends the sessions it signed in. It ends remembered sign-ins only where
  `remember_me` is off — the default, so there are none — or where a security stamp changes on
  `FactorChangedEvent`.

## Pending ceremonies

The options a ceremony issued wait for its answer, for the profile's `timeout`, under the scope
`firewall:<name>:login` or `firewall:<name>:registration` — options of one firewall answer no
other firewall's check path.

- **In the session** (the default): at most five per session, the oldest dropped. A session is
  read and written whole per request, so two requests can both take one item, and a session
  restored from an earlier copy brings a taken item back. A ceremony stays single use by its
  binding, not the storage: an assertion is accepted once (its record's usage count, and its
  refusal of the challenge accepted last), an attestation once (the unique credential id). What is
  left open is replaying an older assertion of the same passkey whose options a restored session
  still holds — bounded by the `timeout`. A stateless firewall keeping them here is refused.
- **In a cache pool** — `CacheOptionsStorageConfig()`, with the cache bundle active: the item is
  claimed under an xtr-lock key and deleted, the one storage taking atomically. Use it on a
  stateless firewall, or on several workers — with a shared cache and a shared lock store.

Every cookie-less request for options creates a session: the session's TTL, the `timeout` and the
options count bound how many.

## Origins and frames

A ceremony's origin must be one of `allowed_origins`, each under the RP id. A ceremony run in a
frame of another origin says so (`crossOrigin`) and names the top-level page (`topOrigin`): it is
refused unless a `top_origin_validator` accepts that page — `HostTopOriginValidator` accepts one
origin. One saying it is cross-origin without naming the page, as older browsers do, is refused
too: there is nothing to weigh. Related origins (`/.well-known/webauthn`) are not supported yet.

## Storage

`persistence` names where passkeys and their users live:

- `InMemoryPersistenceConfig()` — this process; for tests and demonstrations.
- `OrmPersistenceConfig(connection="default", table_prefix="webauthn_")` — a database, with the
  `orm` extra and the orm bundle active (refused naming both otherwise): the tables
  `webauthn_user_entity` and `webauthn_credential_record` join the connection's definitions —
  generate the revision with `orm:migrations:diff`. Each read and write runs in a unit of work of
  its own; every write a ceremony depends on is one conditional statement.
- `CustomPersistenceConfig(credential_record_repository=..., user_entity_repository=..., credentials_revoker=...)`
  — stores of the application's own, each a registered service implementing
  `CredentialRecordRepositoryInterface`, `PublicKeyCredentialUserEntityRepositoryInterface` or
  `CredentialsRevokerInterface`; one left unnamed refuses when first asked, naming its setting.

An application needing columns of its own maps its own class — the model's mapping mixin
(`CredentialRecordMappingMixin`, `UserEntityMappingMixin` from
`xtr_security_webauthn.persistence.mapping`) beside `AbstractCredentialRecord` or
`AbstractUserEntity` on its own declarative base — and names it in `credential_record` or
`user_entity`; the shipped table is then left out. No entity carries the 64 zero bytes the
lookups of an unknown id use: every store refuses that handle.

## Events

| Event | Announced |
|---|---|
| `PublicKeyCredentialCreationOptionsCreatedEvent`, `PublicKeyCredentialRequestOptionsCreatedEvent` | as a ceremony's options are made |
| `AuthenticatorAttestationResponseValidationSucceededEvent` / `...FailedEvent` | a registration's response checked |
| `AuthenticatorAssertionResponseValidationSucceededEvent` / `...FailedEvent` | a sign-in's response checked |
| `BackupStatusChangedEvent` | before a sign-in's success, when its passkey became synced or stopped being |
| `CredentialRecordRegisteredEvent`, `CredentialRecordRemovedEvent` | a passkey the user registered or removed, once stored or gone |

All from `xtr_security_webauthn.event`, on the main dispatcher; the family's
`FactorChangedEvent` precedes them, announced by the service storing a registration or a removal.

## Commands

With the [console](../xtr-console) bundle active — the security bundle brings it — the bundle
registers:

| Command | Does |
|---|---|
| `webauthn:credentials:list <realm> <user>` | the user's passkeys: the whole id (base64url), label, registered, last used, syncable, synced — never a key |
| `webauthn:credentials:remove <realm> <user> <credential-id>` | removes one passkey — an administrator's tool, so the last one too, with a warning; its sessions end at their next request |
| `webauthn:disable <realm> <user>` | forgets every passkey of the user, then the user; first warns that the Signal API can no longer clear them and prints the handle |

An unknown user or passkey exits non-zero, naming it, and announces nothing. The commands go through
the same services as the routes — `webauthn:credentials:remove` through `PasskeyInventory`, under
the user's lock, `webauthn:disable` through the revoker — so each change is announced on
`FactorChangedEvent` and the user is told of it as of their own.

### Dev commands

In the `dev` environment alone, two more drive the real ceremonies with a virtual authenticator,
for signing in without a browser:

| Command | Does |
|---|---|
| `webauthn:dev:register <user> [--realm default] [--label ...] [--display-name ...]` | makes a P-256 passkey and stores it as a registration does — the user's entity first, with a new random handle when they hold none (a stored user keeps their display name) — announces `FactorChangedEvent`, and prints its credential id and key file |
| `webauthn:dev:assert <user> --options <file\|-> [--realm default] [--origin ...] [--no-uv]` | signs a sign-in's options with the user's dev passkey — the one `allowCredentials` names, or their only one — and prints the whole answer the check path takes, as JSON; the counter rises in the key file |

They are gated twice: the bundle registers them only when the kernel's environment is `dev`, and
each refuses to run anywhere else before reading anything. Each refuses an empty `rp_id` too,
naming the setting. The private key is kept in `var/dev/passkeys/<user>-<credential id, hex>.json`
in the project, readable by its owner alone (`0600`), and never printed; a second registration
writes a file of its own. `--origin` defaults to `https://<rp_id>`; `--no-uv` reports the user
present, not verified. `webauthn:dev:assert` sends nothing — the loop runs through the
application's own paths, one cookie jar between them:

```sh
uv run <script> webauthn:dev:register ada
curl -s -c jar -b jar -H 'Content-Type: application/json' -d '{}' \
    https://<rp_id>/login/passkey/options \
  | uv run <script> webauthn:dev:assert ada --options - \
  | curl -s -c jar -b jar -H 'Content-Type: application/json' -d @- \
    https://<rp_id>/login/passkey/check
```

## Frontend

The pages and the script are the application's. The routes answer options as WebAuthn's JSON
and read the credential as the browser's `credential.toJSON()` writes it, so the browser's own
WebAuthn Level 3 calls are the whole client — no library, no script from another origin, a
content security policy of `script-src 'self'`. They are in Chrome and Edge 129, Firefox 119 and
Safari 18.4:

```javascript
const supported = () =>
  typeof globalThis.PublicKeyCredential?.parseCreationOptionsFromJSON === "function" &&
  typeof globalThis.PublicKeyCredential?.parseRequestOptionsFromJSON === "function";

let pending; // one ceremony at a time: a new one aborts the one still waiting
function nextCeremony() {
  pending?.abort();
  pending = new AbortController();
  return pending.signal;
}

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return response.json();
}

async function signIn() {
  const publicKey = PublicKeyCredential.parseRequestOptionsFromJSON(
    await post("/login/passkey/options", {}),
  );
  const credential = await navigator.credentials.get({ publicKey, signal: nextCeremony() });
  return post("/login/passkey/check", credential.toJSON());
}

async function addPasskey(label) {
  const publicKey = PublicKeyCredential.parseCreationOptionsFromJSON(
    await post("/account/passkeys/options", {}),
  );
  const credential = await navigator.credentials.create({ publicKey, signal: nextCeremony() });
  return post("/account/passkeys/register", { credential: credential.toJSON(), label });
}
```

- Where `supported()` is false, say so — "This browser cannot use passkeys; sign in with your
  password" — and keep the password form; never start a ceremony that browser cannot run.
- Some password-manager extensions wrap `navigator.credentials` and hand back a credential
  without `toJSON()`: write the same members by hand, base64url — `id`, `rawId`, `type`,
  `response` (`clientDataJSON` with `attestationObject`, `transports` and
  `publicKeyAlgorithm` for a registration, or with `authenticatorData`, `signature` and
  `userHandle` for a sign-in), `authenticatorAttachment` and `clientExtensionResults`. The agent
  skill's frontend reference holds that fallback.
- Conditional mediation: give the username field `autocomplete="username webauthn"` and, as the
  page loads, call `navigator.credentials.get({ publicKey, mediation: "conditional", signal })`
  once `PublicKeyCredential.isConditionalMediationAvailable()` resolves true.
- Every request must be `Content-Type: application/json`: that is the routes' proof the page sent
  it.
- To serve browsers older than that floor, use
  [`@simplewebauthn/browser`](https://simplewebauthn.dev/docs/packages/browser) instead: its
  `startRegistration({ optionsJSON })` and `startAuthentication({ optionsJSON })` take and give
  the same JSON. Install it, pin its version and bundle it with the application's build — never
  load it from a CDN, which puts another origin's code in every sign-in.

> [!WARNING]
> Never allow CORS with credentials on the options path, the check path or
> `^/account/passkeys`: a policy letting another origin send credentialed JSON there removes the
> protection the exact-JSON rule gives.

## Use in an application

Everything adding this package to an application on
[xtr-dependency-injection](../xtr-dependency-injection) takes — and, read backwards, what removing
it undoes.

- **Install** — `uv add xtr-security-webauthn`, with the `orm` extra to keep passkeys in a
  database (`uv add "xtr-security-webauthn[orm]"`); install [xtr-console](../xtr-console) beside
  it for the commands, and [xtr-cache](../xtr-cache) to keep pending options in a cache pool.
- **Recipe** — `uv run xtr-recipes recipes:sync` does the *Activate* and *Environment* steps below
  and the part of *Configure* a file can hold, and no other: it lists `WebauthnBundle`, writes a
  starting `config/packages/webauthn.py` — the RP id read from `WEBAUTHN_RP_ID`, passkeys kept in
  this process, the decoys' secret read from `WEBAUTHN_FAKE_CREDENTIALS_SECRET` — writes
  `config/routes/webauthn.py`, which serves the passkey routes at their default paths, and adds
  `WEBAUTHN_RP_ID`, `WEBAUTHN_OPTIONS_THROTTLING_SECRET` and `WEBAUTHN_FAKE_CREDENTIALS_SECRET`
  to `.env` with no value, never generated. It prints what a recipe cannot make for you: the
  values, the firewall's authenticator, the access rules, the rate-limiter storage, calling
  `setup(app, kernel)` so the routes file is served, the identifier rule, the firewall's entry
  point beside a form login, the CORS warning, the notices (and two-factor's
  `recency_requires_second_factor`), the page and the database revision. It does not call `setup`
  itself.
- **Activate** — `WebauthnBundle: {"all": True}` in `BUNDLES` in `<app>/config/bundles.py`,
  imported from `xtr_security_webauthn.bundle`. Then call `setup(app, kernel)` where the
  application is served: it mounts the routes file's routes.
- **Brings along** — the [security](../xtr-security), [clock](../xtr-clock),
  [event dispatcher](../xtr-event-dispatcher) and [HTTP kernel](../xtr-http-kernel) bundles,
  which this bundle requires; the [lock](../xtr-lock) bundle, xtr-lock being a dependency — the
  firewall's login throttling and every auto-locked rate limiter then lock across processes —
  The [cache](../xtr-cache), orm, console and logging bundles are never brought along: with one
  active, the package uses it — the cache bundle is probed where the cache options storage is
  chosen. Two-factor is neither brought nor probed: the family's factor-change guard is how they
  meet.
- **Configure** — with no configuration the bundle builds and boots, and no firewall asks for a
  passkey. `<app>/config/packages/webauthn.py` returns the `WebauthnConfig` naming the RP id —
  every allowed origin under it — and where passkeys live; see [Configure](#configure). In
  `<app>/config/packages/security.py`, a firewall with `stateless=False` lists
  `WebauthnAuthenticatorConfig(options_throttling=OptionsThrottlingConfig(secret=env("WEBAUTHN_OPTIONS_THROTTLING_SECRET")))`
  — without the secret the first request for options fails, naming it — and its
  `identifier_normalizer` when the user provider folds case or trims. Register a `StorageInterface`
  service for the options counts: without one the build is refused, naming `options_throttling`.
  The default options storage keeps pending options in the firewall's session: register a
  `SessionStorageInterface` (xtr-http-foundation) for the stateful firewall, or choose the cache
  storage for a stateless one.
  The access rules give `^/account/passkeys` `IS_AUTHENTICATED_FULLY` and the options and check
  paths (`^/login/passkey`) `PUBLIC_ACCESS`. Without two-factor's codes by email, add a
  `FactorChangedEvent` listener telling users of every passkey added or removed — NIST SP
  800-63B-4 asks for that notice. Write the page at `/account/passkeys` with
  `PasskeyManagement()`. With `OrmPersistenceConfig()`, generate the revision with
  `orm:migrations:diff`.
- **Environment** — `WEBAUTHN_RP_ID`, the site's domain; `WEBAUTHN_OPTIONS_THROTTLING_SECRET`, what
  the options counts are keyed with; `WEBAUTHN_FAKE_CREDENTIALS_SECRET`, what the decoys are made
  with — each secret 32 bytes at least, and each its own. Set the secrets in `.env.local` or the
  deployment's environment, never in `.env`; each is read the first time it is needed, and a
  missing one is named then.
- **Ignore** — nothing of its own: only the dev commands write into the project, under
  `var/dev/passkeys/`, which the console's recipe already ignores with the rest of `var/`.
- **Remove** — `uv run xtr-recipes recipes:remove xtr-security-webauthn`, then undo the steps it
  printed: drop the `WebauthnAuthenticatorConfig` and the `^/account/passkeys` and `^/login/passkey`
  rules from `config/packages/security.py`, the page, and the tables of a database persistence in a
  new revision; then `uv remove xtr-security-webauthn`.
- **Check** — `debug:bundles` lists `webauthn` as active, with `security` among the bundles it
  requires; `debug:firewall main` names the passkey authenticator as the entry point
  (`FallbackWebauthnAuthenticator`, or `WebauthnAuthenticator` with a `login_path`) and lists
  `AssertionOptionsListener` at priority `0`; `list webauthn` names the commands.

## Kernel / bundle

```python
# app/config/bundles.py
from xtr_security_webauthn.bundle import WebauthnBundle

BUNDLES = {
    WebauthnBundle: {"all": True},
}
```

`WebauthnBundle` (`@as_bundle("webauthn", config=WebauthnConfig)`) opens the firewall key
`webauthn` in `prepend_extension`. Its `load_extension` registers the stores, the ceremonies, the
services behind the routes and the routes, the two voters, the listener signing out a session
whose passkey was removed, and — with the console bundle active — the commands. Its `process`
refuses what nothing can serve — a database without the orm bundle, a store named and not
registered, session options on a stateless firewall, a cache pool without the cache bundle,
options counted with no `StorageInterface` — and registers the recency guard where no
`FactorChangeGuardInterface` is. A setting only the application can supply — the RP id, the
secrets, where passkeys live — is checked where it is used: the bundle builds and boots without
it.

## Errors

Import from `xtr_security_webauthn.exception`; every one derives from `WebauthnError`, a
`SecurityError`. The ones met while a passport is checked are `AuthenticationError`s too, which
the firewall answers with the failure answer.

| Error | Raised when |
|---|---|
| `InvalidDataError` | a value is not what WebAuthn's data says: a malformed credential, an option out of range, a label breaking the rules |
| `AuthenticatorResponseVerificationError` | a response failed a step of the ceremony — answered with the generic message |
| `InvalidUserHandleError` | a user handle is not the credential's |
| `CounterError` | a signature counter did not rise |
| `AttestationStatementError` | an attestation does not verify |
| `UnknownCredentialError` | the store holds no passkey for the id — answered `unknown_credential` where the Signal API may use it |
| `CredentialAlreadyRegisteredError` | a credential id some user holds already |
| `RegistrationConflictError` | a user's first registration lost to another made at the same time |
| `UnsupportedFeatureError` | something WebAuthn allows that the package does not accept |
| `InvalidConfigurationError` | a setting missing or unusable; the message names it |

## Security notes

- Every refusal on the check path answers the family's one message; the failing step and the
  credential id — masked: its first six base64url characters and its length — go to the log and
  `LoginFailureEvent` only. Logs never carry a whole credential id or user handle.
- An unknown id and a passkey of another realm are refused before a passport exists, so login
  throttling does not count them: credential ids are random and 16 bytes at least, and each
  refusal spends the options it named.
- A session signed in with a passkey is looked up on each request; once the passkey is removed the
  session is signed out. A store failing that lookup ends the request in error: the session is
  never served as signed in on a guess.
- Registration is "add a passkey to the signed-in user". Passwordless sign-up is the application's
  own flow over `PasskeyRegistration`.
- Options counting, the per-user removal lock and a cached option's claim span processes only with
  shared stores: on several workers, give the rate limiter, the lock bundle and the cache shared
  backends.

## Upgrading

The package reads WebAuthn's binary formats through python-fido2, required as `fido2>=2.3,<3`: a
new major of fido2 may change what the package relies on, so it is taken only once the package
is checked against it. fido2 itself caps the `cryptography` it installs beside (2.3 requires
`cryptography>=40,<54`), so a new major of `cryptography` waits for a fido2 release that
allows it.

## Development

Developed in the [python-xtr](https://github.com/xterr/python-xtr) monorepo, under
`packages/xtr-security-webauthn`; run the commands below from there. The
`python-xtr-security-webauthn` repository is a read-only copy, so send issues and pull requests
to the monorepo.

```sh
uv sync --all-packages --all-extras
uv run ruff check && uv run ruff format --check && uv run basedpyright && uv run ty check && uv run pytest --cov
```

### Checking in a browser

The tests answer every ceremony with a virtual authenticator of their own. Before a release that
touches the ceremonies, the routes or the [Frontend](#frontend) guidance, check once by hand that
a real browser agrees: Chromium's virtual authenticator, driven through Playwright. This check is
not run in CI — neither Playwright nor a browser is a dependency of the package.

1. Serve an application at `http://localhost:8000` with `WEBAUTHN_RP_ID=localhost` — WebAuthn
   counts `localhost` as a secure origin, and the default origins allow it — whose firewall signs
   in with a password and a passkey (the form login its `entry_point`), with the page and the
   script of [Frontend](#frontend).
2. Install the browser: `uv run --with playwright playwright install chromium`.
3. Run a script giving the page a virtual authenticator, with
   `uv run --with playwright python check_passkeys.py`:

```python
"""Drive passkeys through Chromium's virtual authenticator, against a served application."""

import asyncio

from playwright.async_api import async_playwright

BASE = "http://localhost:8000"


async def main() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        cdp = await page.context.new_cdp_session(page)
        await cdp.send("WebAuthn.enable")
        authenticator = await cdp.send(
            "WebAuthn.addVirtualAuthenticator",
            {
                "options": {
                    "protocol": "ctap2",
                    "ctap2Version": "ctap2_1",
                    "transport": "internal",
                    "hasResidentKey": True,
                    "hasUserVerification": True,
                    "isUserVerified": True,
                    "automaticPresenceSimulation": True,
                },
            },
        )
        await page.goto(f"{BASE}/login")
        ...  # sign in with the password; on /account/passkeys, call addPasskey("laptop")
        stored = await cdp.send("WebAuthn.getCredentials", authenticator)
        print(len(stored["credentials"]), "passkey held by the browser")
        ...  # sign out; on /login, call signIn()
        await browser.close()


asyncio.run(main())
```

Check, in the page or the script's own requests:

- **Registration** — `201 {"status": "registered"}`; `/account/passkeys/list` shows the passkey,
  `syncable` and `synced` false.
- **Sign-in** — a usernameless `signIn()` answers `{"status": "signed_in"}`, and the list then
  marks the passkey `current`.
- **Presence only** — after `WebAuthn.setUserVerified` with `isUserVerified: false`, a sign-in
  still succeeds, records no `mfa`, and beside two-factor is asked for the second step; with
  `user_verification=UserVerificationRequirement.REQUIRED` on the firewall it is refused.
- **Synced** — an authenticator added with `defaultBackupEligibility` and `defaultBackupState`
  true registers a passkey listed `syncable` and `synced`.
- **Removed** — remove the passkey through `/account/passkeys/remove`: the session it signed in is
  signed out at its next request. A usernameless sign-in with it then answers
  `401 {"error": "unknown_credential", ...}`; where the browser supports the Signal API, the
  page's `signalUnknownCredential` call makes `WebAuthn.getCredentials` list it no more.
- **Wrong origin** — on the same page served at `http://127.0.0.1:8000`, the browser refuses the
  ceremony itself, as the RP id is not that origin's, and nothing reaches the check path.

## License

MIT — see [LICENSE](LICENSE).

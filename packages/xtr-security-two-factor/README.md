<div align="center">

# xtr-security-two-factor

**A second sign-in step for xtr security: after the first factor, a code from an authenticator app, a backup code or a trusted device.**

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

The package is being built in steps; [Layout](#layout) lists what is in place. The authenticator,
the firewall step, the providers — authenticator apps, backup codes —, trusted devices,
throttling, storage and the bundle follow.

## Install

```sh
uv add xtr-security-two-factor
```

Requires Python 3.14.4+. It depends on the security family's [core](../xtr-security-core) and
[HTTP edge](../xtr-security-http), the [event dispatcher contracts](../xtr-event-dispatcher-contracts),
the [HTTP message contracts](../xtr-http-message-contracts) and the [clock](../xtr-clock) — all
come with it.

## Quick start

Follows with the authenticator and the bundle: a firewall gains a `two_factor` authenticator, and a
user with a second factor enrolled is asked for a code after the first factor.

## Events

Every moment of the second step is announced as an event of its own class, naming the firewall it
happened on; a listener subscribes to the class, or to the name `TwoFactorAuthenticationEvents`
holds for it. Nothing announces them yet: the authenticator, the firewall step and the providers
that do follow.

| Event | Name | Carries | Announced when |
|---|---|---|---|
| `TwoFactorAuthenticationRequiredEvent` | `REQUIRE` | request, pending token, firewall | a pending sign-in reaches a path it may not use yet |
| `TwoFactorAuthenticationFormEvent` | `FORM` | request, pending token, firewall | the code form is requested while the step is pending |
| `TwoFactorAuthenticationAttemptEvent` | `ATTEMPT` | request, pending token, firewall | a code is submitted, before anything checks it |
| `TwoFactorAuthenticationSuccessEvent` | `SUCCESS` | request, pending token, firewall | a code proved one provider |
| `TwoFactorAuthenticationFailureEvent` | `FAILURE` | request, pending token, firewall | a code did not prove the current provider |
| `TwoFactorAuthenticationCompleteEvent` | `COMPLETE` | request, the first factor's token, firewall | every provider is proven: the user is fully signed in |
| `TwoFactorAuthenticationSkippedEvent` | `SKIPPED` | request, the first factor's token, firewall | a condition kept the step from starting |
| `TwoFactorCodeCheckEvent` | `CHECK` | user, code, firewall | a code is about to be checked |
| `TwoFactorCodeValidEvent` | `CODE_VALID` | user, code, firewall | the provider accepted the code |
| `TwoFactorCodeInvalidEvent` | `CODE_INVALID` | user, code, firewall | the provider refused the code |
| `TwoFactorCodeReusedEvent` | `CODE_REUSED` | user, code, firewall | a code accepted before was submitted again |
| `BackupCodeConsumedEvent` | `BACKUP_CODE_CONSUMED` | user, codes left, firewall | a backup code finished a step |
| `TrustedDeviceAddedEvent` | `TRUSTED_DEVICE_ADDED` | request, user, firewall | the user trusted a browser to skip the step for a while |
| `TrustedDeviceTheftEvent` | `TRUSTED_DEVICE_THEFT` | request, user, firewall | a replaced trust cookie came back: someone holds a copy |

The code events keep the code out of their text form — a one-time code is a secret until it is
spent — and a listener writing a log line leaves it out too. `TwoFactorAuthenticationCompleteEvent`,
not the login events the first factor raised, is the moment a user is really signed in.

## Use in an application

Follows with the bundle, as the Install, Recipe, Activate, Brings along, Configure, Environment,
Ignore, Remove and Check steps.

## Kernel / bundle

Follows with the bundle.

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
| `ReusedTwoFactorCodeError` | `AuthenticationError`, `TwoFactorError` | A code accepted before, submitted again — "This verification code has already been used." |
| `ExpiredTwoFactorAuthenticationError` | `AuthenticationError`, `TwoFactorError` | A pending sign-in kept longer than it may be: the sign-in starts again |
| `TwoFactorProviderNotFoundError` | `AuthenticationError`, `TwoFactorError` | A code checked for a provider the application does not register; `provider_name`, and `%provider%` in its message data, name it |
| `UnknownTwoFactorProviderError` | `TwoFactorError`, `ValueError` | A provider name the pending token or the registry does not know |
| `TwoFactorProviderLogicError` | `TwoFactorError` | A provider completed before it was prepared: a mistake in the code driving the step |
| `UnexpectedTokenError` | `TwoFactorError` | A token that is not pending, where a pending one was expected |
| `InvalidConfigurationError` | `TwoFactorError`, `ValueError` | A setting only the application can supply, missing or unusable — the message names it |

## Layout

```
xtr_security_two_factor/
├── event/                         the events the second step announces
├── exception/                     the errors, one family under one base
└── two_factor_authentication_events.py   the names the events are dispatched under
```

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

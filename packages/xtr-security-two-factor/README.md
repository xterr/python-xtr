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

## Use in an application

Follows with the bundle, as the Install, Recipe, Activate, Brings along, Configure, Environment,
Ignore, Remove and Check steps.

## Kernel / bundle

Follows with the bundle.

## Layout

```
xtr_security_two_factor/
└── __init__.py                    the package root and its version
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

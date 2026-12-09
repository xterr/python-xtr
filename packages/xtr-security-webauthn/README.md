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

> [!NOTE]
> The package is being built: the ceremonies, the passkey authenticator, the routes and the
> bundle land one by one before its first release.

## Install

```sh
uv add xtr-security-webauthn
```

## Use in an application

- **Install** — `uv add xtr-security-webauthn`.
- **Recipe** — lists the bundle in `config/bundles.py`; nothing more.
- **Activate** — `WebauthnBundle` in the application's bundles, for every environment.
- **Brings along** — the security, clock, event-dispatcher and HTTP-kernel bundles; the lock
  bundle, and the cache bundle where xtr-cache is installed.
- **Configure** — `WebauthnConfig(rp_id=..., persistence=...)` in
  `config/packages/webauthn.py`; a firewall listing `WebauthnAuthenticatorConfig`, its
  `options_throttling.secret` set and a rate-limiter `StorageInterface` service registered;
  `setup(app, kernel)` and the `webauthn_enrollment` routes behind the access rule
  `^/account/passkeys` `IS_AUTHENTICATED_FULLY`.
- **Environment** — nothing of its own yet.
- **Ignore** — nothing.
- **Remove** — drop the bundle, the configuration and the routes.
- **Check** — `debug:bundles` lists `webauthn` active; `debug:firewall <name>` the
  authenticator and its options listener.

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

## License

MIT — see [LICENSE](LICENSE).

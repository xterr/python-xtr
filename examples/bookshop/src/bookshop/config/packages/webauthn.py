"""Passkeys: the relying party they are made for, where they are kept, and the decoys' secret.

``WEBAUTHN_RP_ID`` is the site's domain — `localhost` in dev, which WebAuthn counts as a
secure origin, so a ceremony runs on `http://localhost:8000` in this environment. With no
origin listed, `https://<rp_id>` alone is allowed — and `http://localhost`, any port, for
a `localhost` RP id — which is what the local pages need.

The passkeys and their users are kept in this process, which forgets them when it ends —
swap ``InMemoryPersistenceConfig()`` for ``OrmPersistenceConfig()`` (the package's `orm` extra,
with the orm bundle active) and generate the revision with ``orm:migrations:diff`` as soon as
they have to outlive a restart.

``WEBAUTHN_FAKE_CREDENTIALS_SECRET`` makes the decoys a username-first sign-in offers for a
username holding no passkey — stable per username, random-looking to anyone without the
secret, recognised by the server from the id alone, so an unknown user, a password-only user
and a user whose passkeys were all removed are answered alike.
``WEBAUTHN_OPTIONS_THROTTLING_SECRET`` derives the keys each client's requests for options
are counted under, read by the shop firewall's `OptionsThrottlingConfig` in
`config/packages/security.py`.

No firewall asks for a passkey until it lists ``WebauthnAuthenticatorConfig()`` under its
``authenticators`` — the shop firewall does. No variable is read while the application builds:
the first ceremony reads them and names a missing one.
"""

from __future__ import annotations

from xtr_dependency_injection import configure, env
from xtr_security_webauthn.bundle import InMemoryPersistenceConfig, WebauthnConfig

__all__ = ["webauthn"]


@configure
def webauthn() -> WebauthnConfig:
    """Name the relying party, keep the passkeys in this process, read the decoys' secret."""
    return WebauthnConfig(
        rp_id=env("WEBAUTHN_RP_ID"),
        rp_name="The Bookshop",
        persistence=InMemoryPersistenceConfig(),
        fake_credentials_secret=env("WEBAUTHN_FAKE_CREDENTIALS_SECRET"),
    )

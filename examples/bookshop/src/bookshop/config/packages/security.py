"""The security family: users, hashers, the role hierarchy, and the firewalls over the routes.

The users are declared inline (``InMemoryUserProviderConfig``) — three accounts whose passwords
are stored as the argon2id hashes ``security:hash-password`` prints, so the ``/token`` route's
``UserPasswordHasher`` and the shop firewall's form login verify them. ``password_hashers`` maps
the in-memory user class to the secure default, so the stored hashes and a fresh one agree.
``role_hierarchy`` makes ``ROLE_ADMIN`` reach ``ROLE_USER``, so an admin need not list both.

Two firewalls, matched in order — first match wins, so the ``shop`` one is named first:

- ``shop`` — the sign-in and account pages, **stateful**: a pending sign-in of the second step
  waits in the session between the two factors. Three authenticators: the form login is its
  entry point (``FormLoginConfig``, both forms carrying a forgery token), the second step
  after it (``TwoFactorAuthenticatorConfig`` — the code form at ``/2fa``, checked at
  ``/2fa_check``, its codes counted per account), and the passkey sign-in
  (``WebauthnAuthenticatorConfig`` — its options and check paths answer JSON for the page's
  script, each client's requests for options counted). Login throttling counts the passwords
  while the step counts the codes. The logout (``LogoutConfig``) asks every request for a
  forgery token, so another site cannot sign the user out.
- ``api`` — every route the shop firewall leaves alone, **stateless**, accepting a self-issued
  token (``JwtAuthenticatorConfig`` — the JWT bundle wires it, reading its keys from
  ``config/packages/jwt.py``). It loads the user named by the token's ``sub`` claim through the
  ``users`` provider, so a token carries identity and the store carries roles. A user is named
  by its email, so the owner of an order — the ``email`` it was placed under — is the user the
  ``ORDER_VIEW`` voter grants it to.

``access_control`` is tried in order: the shop's login pages, the passkey sign-in's paths and the
logout are open to anyone, the code form and its check path to a sign-in halfway through
(``IS_AUTHENTICATED_2FA_IN_PROGRESS``), and the account pages — the enrolment routes, the passkey
routes and the pages beside them — to a finished sign-in (``IS_AUTHENTICATED_FULLY``); then the
api slice as before: the admin slice needs ``ROLE_ADMIN``, a single order (``/orders/{number}``)
and ``/me`` need a signed-in caller, and everything else — the catalog, search, the order list
and placing an order, health, the token endpoint and the docs — stays open, the way the shop has
always served it.
"""

from __future__ import annotations

from xtr_dependency_injection import configure, env
from xtr_security.bundle import (
    AccessControlConfig,
    AutoHasherConfig,
    FirewallConfig,
    FormLoginConfig,
    InMemoryUserProviderConfig,
    LoginThrottlingConfig,
    LogoutConfig,
    SecurityConfig,
)
from xtr_security_core import InMemoryUser
from xtr_security_jwt.bundle import JwtAuthenticatorConfig
from xtr_security_two_factor.bundle import (
    TwoFactorAuthenticatorConfig,
    TwoFactorThrottlingConfig,
)
from xtr_security_webauthn.bundle import (
    OptionsThrottlingConfig,
    WebauthnAuthenticatorConfig,
)

__all__ = ["security"]

# A PHC hash string is one indivisible token, so it cannot be wrapped under the line length.
_ADA_HASH = "$argon2id$v=19$m=65536,t=3,p=4$84Osb6GwrtwqCCOPLv7PMA$UGqYyf69GjxPgMuLp7//CRssG9JCiNWOKgpTyB3yOeg"  # noqa: E501
_LIN_HASH = "$argon2id$v=19$m=65536,t=3,p=4$N/oM9ZpvzINxhDdN71LdZw$8ncZYixbZXbQKfvRnYJG3kYoZVBSCVJg8KmnG4HKiKE"  # noqa: E501
_ROOT_HASH = "$argon2id$v=19$m=65536,t=3,p=4$D3kWuxxpnB617MT3c0ENtw$yvaPVytfC91xY6jjwbBp8wFkZUICd8lkvvAJpw2rNRI"  # noqa: E501


@configure
def security() -> SecurityConfig:
    """Three inline users, an admin role above the user role, the shop and the api firewalls."""
    return SecurityConfig(
        providers={
            "users": InMemoryUserProviderConfig(
                users={
                    "ada@example.com": {"password": _ADA_HASH, "roles": ("ROLE_USER",)},
                    "lin@example.com": {"password": _LIN_HASH, "roles": ("ROLE_USER",)},
                    "root@example.com": {"password": _ROOT_HASH, "roles": ("ROLE_ADMIN",)},
                },
            ),
        },
        password_hashers={InMemoryUser: AutoHasherConfig()},
        role_hierarchy={"ROLE_ADMIN": ("ROLE_USER",)},
        firewalls={
            # Named first: firewalls are matched in order, and the api one
            # claims everything. The login page is the entry point — a form
            # login is a real challenge — so an unauthenticated request to a
            # shop page is sent to /login; the passkey sign-in, carrying no
            # login_path, answers 401 in JSON for the page's script instead.
            "shop": FirewallConfig(
                pattern=r"^/(login|logout|2fa|account)",
                stateless=False,
                provider="users",
                logout=LogoutConfig(),
                login_throttling=LoginThrottlingConfig(
                    secret=env("SHOP_LOGIN_THROTTLING_SECRET"),
                ),
                authenticators=(
                    FormLoginConfig(login_path="/login", enable_csrf=True),
                    TwoFactorAuthenticatorConfig(
                        enable_csrf=True,
                        throttling=TwoFactorThrottlingConfig(
                            secret=env("TWO_FACTOR_THROTTLING_SECRET"),
                        ),
                    ),
                    WebauthnAuthenticatorConfig(
                        options_throttling=OptionsThrottlingConfig(
                            secret=env("WEBAUTHN_OPTIONS_THROTTLING_SECRET"),
                        ),
                    ),
                ),
            ),
            "api": FirewallConfig(
                pattern=r"^/",
                provider="users",
                authenticators=(JwtAuthenticatorConfig(),),
            ),
        },
        access_control=(
            # The shop's pages, narrow rules first: the login page and the
            # passkey sign-in's paths open to anyone, the second step's code
            # form to a sign-in halfway through, the account pages to a
            # finished sign-in.
            AccessControlConfig(path=r"^/login", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/logout", attribute="PUBLIC_ACCESS"),
            AccessControlConfig(path=r"^/2fa", attribute="IS_AUTHENTICATED_2FA_IN_PROGRESS"),
            AccessControlConfig(path=r"^/account", attribute="IS_AUTHENTICATED_FULLY"),
            # The api slice, as the shop has always served it.
            AccessControlConfig(path=r"^/admin", attribute="ROLE_ADMIN"),
            AccessControlConfig(path=r"^/orders/.+", attribute="IS_AUTHENTICATED"),
            AccessControlConfig(path=r"^/me", attribute="IS_AUTHENTICATED"),
            AccessControlConfig(path=r"^/", attribute="PUBLIC_ACCESS"),
        ),
    )

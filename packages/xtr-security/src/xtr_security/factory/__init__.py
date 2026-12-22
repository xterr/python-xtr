"""Authenticator factories: building a firewall's authenticators from configuration.

An :class:`AuthenticatorFactoryInterface` turns an authenticator configuration a
firewall lists into the services that authenticate its requests; the built-ins
are :class:`AccessTokenFactory`, building a bearer authenticator over a token
handler, :class:`HttpBasicFactory`, building the browser's own credential
prompt, :class:`FormLoginFactory`, building a form's submission,
:class:`JsonLoginFactory`, building a JSON document,
:class:`LoginLinkFactory`, building a signed link a request follows,
:class:`RememberMeFactory`, building the cookie that outlives the session,
:class:`RemoteUserFactory` and :class:`X509Factory`, building the proofs a
request arrives already carrying, and — when the ``oidc`` extra is installed
— :class:`OidcLoginFactory`, building an authorization-code login. A
third-party bundle registers its own through
:func:`add_authenticator_factory`; one that also implements
:class:`FirewallListenerFactoryInterface` adds steps of its own to the
listener chain of every firewall listing its authenticator. Such a bundle
answers its login through :func:`register_success_handler` and
:func:`register_failure_handler`, as the built-ins do: the family's default
handler, or the application's own wrapped so it is handed the login's options
and the firewall's name, under the lifetime of the handler it wraps.
"""

from __future__ import annotations

from .access_token_factory import AccessTokenFactory
from .authenticator_factory_interface import AuthenticatorFactoryInterface
from .firewall_listener_factory_interface import FirewallListenerFactoryInterface
from .form_login_factory import FormLoginFactory
from .http_basic_factory import HttpBasicFactory
from .json_login_factory import JsonLoginFactory
from .login_handlers import register_failure_handler, register_success_handler
from .login_link_factory import LoginLinkFactory
from .oidc_login_factory import OidcLoginFactory
from .pre_authenticated_factory import RemoteUserFactory, X509Factory
from .remember_me_factory import RememberMeFactory
from .stateless_authenticator_factory_interface import StatelessAuthenticatorFactoryInterface

__all__ = [
    "AccessTokenFactory",
    "AuthenticatorFactoryInterface",
    "FirewallListenerFactoryInterface",
    "FormLoginFactory",
    "HttpBasicFactory",
    "JsonLoginFactory",
    "LoginLinkFactory",
    "OidcLoginFactory",
    "RememberMeFactory",
    "RemoteUserFactory",
    "StatelessAuthenticatorFactoryInterface",
    "X509Factory",
    "register_failure_handler",
    "register_success_handler",
]

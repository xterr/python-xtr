"""The factory that builds a firewall's passkey sign-in from configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_dependency_injection import bundle_active
from xtr_security.bundle import (
    AuthenticatorFactoryInterface,
    FirewallListenerFactoryInterface,
    SecurityConfig,
)

from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall
from xtr_security_webauthn.bundle.webauthn_authenticator_config import (
    WebauthnAuthenticatorConfig,
)
from xtr_security_webauthn.bundle.webauthn_config import WebauthnConfig
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

from ._authenticator_wiring import register_authenticator, register_check_listener
from ._listener_wiring import (
    register_drop_listener,
    register_options_limiter,
    register_options_listener,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey

__all__ = ["WebauthnAuthenticatorFactory"]


@final
class WebauthnAuthenticatorFactory(AuthenticatorFactoryInterface, FirewallListenerFactoryInterface):
    """Builds a firewall's passkey sign-in from a :class:`WebauthnAuthenticatorConfig`.

    Registered onto the security bundle's authenticator registry under the key
    ``webauthn``. For each firewall listing the configuration it registers,
    all of them the firewall's own: the authenticator checking an assertion
    posted to the check path, built per request; the listener running the
    ceremony over its passports, on the firewall's dispatcher; the listener
    answering the options path, in the firewall's chain; the firewall's count
    of options asked; the drop of a session's pending registrations at its
    sign-ins and out; and the settings the passkey routes read of the
    firewall, under its name.

    With a login page the authenticator is a real entry point, sending an
    unauthenticated request there; without one it answers such a request
    ``401`` in JSON, and a real entry point of the firewall — a login form —
    wins over it.
    """

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        """Name this kind of authenticator ``webauthn``."""
        return "webauthn"

    @property
    @override
    def priority(self) -> int:
        """Run at the default priority: its check path is its own."""
        return 0

    @property
    @override
    def config_type(self) -> type:
        """Build instances of :class:`WebauthnAuthenticatorConfig`."""
        return WebauthnAuthenticatorConfig

    def entry_point_kind(self, config: object) -> str:
        """Answer ``real`` with a login page to send the caller to, ``fallback`` without one."""
        if cast("WebauthnAuthenticatorConfig", config).login_path is not None:
            return "real"
        return "fallback"

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        """Register the authenticator and the listener checking its ceremony.

        The user is loaded by the firewall's provider, through the passport's
        user badge, once the assertion named one: the provider is not asked
        for here.

        Raises:
            InvalidConfigurationError: When the firewall lists passkeys more
                than once, or counts its options under the decoys' secret.
        """
        del user_provider
        settings = cast("WebauthnAuthenticatorConfig", config)
        _refuse_passkeys_listed_twice(builder, firewall_name)
        bundle = _bundle_config(builder)
        _refuse_a_shared_secret(firewall_name, settings, bundle)
        register_check_listener(
            services, firewall_name, clock_active=bundle_active(builder, "clock")
        )
        return (
            register_authenticator(
                services,
                firewall_name,
                settings,
                signal_unknown_credentials=bundle.signal_unknown_credentials,
            ),
        )

    @override
    def create_listeners(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
    ) -> Sequence[str]:
        """Register the options listener, the count it keeps, and the firewall for the routes.

        Returns:
            The qualifier the options listener runs under in the chain.
        """
        settings = cast("WebauthnAuthenticatorConfig", config)
        clock_active = bundle_active(builder, "clock")
        limiter = register_options_limiter(
            services,
            firewall_name,
            settings,
            decoy_secrets=_bundle_config(builder).fake_credentials_secret,
            lock_active=bundle_active(builder, "lock"),
            clock_active=clock_active,
        )
        _ = services.instance(
            WebauthnFirewall(
                firewall_name,
                settings.realm,
                settings.request_profile,
                settings.creation_profile,
                limiter,
            ),
            qualifier=firewall_name,
        )
        register_drop_listener(services, firewall_name)
        return (
            register_options_listener(
                services, builder, firewall_name, settings, limiter, clock_active=clock_active
            ),
        )


def _bundle_config(builder: ContainerBuilder) -> WebauthnConfig:
    """Return the bundle's configuration, or its defaults where the bundle is not active."""
    if not bundle_active(builder, "webauthn"):
        return WebauthnConfig()
    return builder.get_extension_config(WebauthnConfig)


def _refuse_passkeys_listed_twice(builder: ContainerBuilder, firewall_name: str) -> None:
    """Refuse a firewall listing passkeys more than once, before anything of it is registered.

    Raises:
        InvalidConfigurationError: When the firewall lists more than one
            :class:`WebauthnAuthenticatorConfig`.
    """
    firewall = builder.get_extension_config(SecurityConfig).firewalls.get(firewall_name)
    listed = (
        0
        if firewall is None
        else sum(
            isinstance(authenticator, WebauthnAuthenticatorConfig)
            for authenticator in firewall.authenticators
        )
    )
    if listed > 1:
        raise InvalidConfigurationError(
            f'The firewall "{firewall_name}" lists {listed} WebauthnAuthenticatorConfig in its '
            "authenticators; a firewall signs in with passkeys once, so list one."
        )


def _refuse_a_shared_secret(
    firewall_name: str, settings: WebauthnAuthenticatorConfig, bundle: WebauthnConfig
) -> None:
    """Refuse options counted under a secret decoys are made with.

    Compared as written: a value read from the environment compares as the
    variable it stands for.

    Raises:
        InvalidConfigurationError: When ``options_throttling.secret`` is one of
            ``fake_credentials_secret``.
    """
    throttling = settings.options_throttling
    secrets = bundle.fake_credentials_secret
    decoy_secrets = (secrets,) if isinstance(secrets, str) else tuple(secrets or ())
    if throttling is None or throttling.secret is None:
        return
    if any(throttling.secret == secret for secret in decoy_secrets):
        raise InvalidConfigurationError(
            f'The firewall "{firewall_name}" counts its options under "options_throttling.secret", '
            'which is one of "fake_credentials_secret": give each a secret of its own.'
        )

"""The factory that builds a firewall's second step from configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_clock import ClockInterface
from xtr_dependency_injection import bundle_active, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security.bundle import (
    AuthenticatorFactoryInterface,
    FirewallListenerFactoryInterface,
    SecurityConfig,
    firewall_dispatcher_name,
)
from xtr_security_core.authentication.token.storage.token_storage_interface import (
    TokenStorageInterface,
)
from xtr_security_http.http_utils import HttpUtils

from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from ._access_listener_wiring import register_access_listener
from ._handler_wiring import register_handlers
from ._kernel_listener_wiring import register_kernel_listeners
from ._listener_wiring import register_listeners
from ._security_context import security_context_of
from ._throttling_wiring import register_throttling

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )

__all__ = ["TwoFactorFactory"]

#: Where the second step's authenticator sits in a firewall's order: after
#: every first factor. Its check path is its own, so the order decides
#: nothing a request depends on; last is where a reader looks for a step
#: that follows the others.
_PRIORITY = -100


@final
class TwoFactorFactory(AuthenticatorFactoryInterface, FirewallListenerFactoryInterface):
    """Builds a firewall's second step from a :class:`TwoFactorAuthenticatorConfig`.

    Registered onto the security bundle's authenticator registry under the
    key ``two_factor``. For each firewall listing the configuration it
    registers, all of them the firewall's own: the step's three answers — the
    application's, or the defaults, redirecting or speaking JSON — the
    listeners the firewall's login runs the step through, on the firewall's
    own dispatcher — the counting of its codes among them, unless its
    throttling is off, in the count of the firewall's security context, and
    the acceptance of a backup code when the deployment offers them — the
    listeners of the lifecycle answering a denied pending sign-in and
    preparing its providers, on the main one, the authenticator checking a
    submitted code, built per request over the request's storage, and the
    step of the firewall's chain holding a pending sign-in to the paths of its
    second step.

    The authenticator never answers a request nothing authenticated: it is
    no entry point. Beside a first factor that is one — a form login — the
    firewall's entry point stays that first factor's.
    """

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        """Name this kind of authenticator ``two_factor``."""
        return "two_factor"

    @property
    @override
    def priority(self) -> int:
        """Run after every first factor."""
        return _PRIORITY

    @property
    @override
    def config_type(self) -> type:
        """Build instances of :class:`TwoFactorAuthenticatorConfig`."""
        return TwoFactorAuthenticatorConfig

    def entry_point_kind(self, config: object) -> str:
        """Answer that the authenticator never answers an unauthenticated request."""
        del config
        return "none"

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        """Register the step's answers and listeners, and the authenticator over them.

        The step loads no user of its own — it proves the user the first
        factor loaded — so the firewall's provider is not asked for.

        Raises:
            InvalidConfigurationError: When the firewall lists the step more
                than once.
        """
        del user_provider
        _refuse_a_second_step_listed_twice(builder, firewall_name)
        settings = cast("TwoFactorAuthenticatorConfig", config)
        firewall = builder.get_extension_config(SecurityConfig).firewalls[firewall_name]
        clock_active = bundle_active(builder, "clock")
        handlers = register_handlers(
            services,
            firewall_name,
            settings,
            translated=bundle_active(builder, "translation"),
        )
        register_listeners(
            services,
            firewall_name,
            settings.realm,
            backup_codes=_offers_backup_codes(builder),
            trusted_devices=_trusts_browsers(builder),
        )
        register_throttling(
            services,
            firewall_name,
            settings,
            context_key=security_context_of(firewall_name, firewall),
            lock_active=bundle_active(builder, "lock"),
            clock_active=clock_active,
        )
        register_kernel_listeners(
            services,
            firewall_name,
            settings,
            authentication_required_handler=handlers["authentication_required_handler"],
        )
        return (
            _register_authenticator(
                services,
                firewall_name,
                settings,
                handlers,
                clock_active=clock_active,
                trusted_devices=_trusts_browsers(builder),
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
        """Register the chain's step holding a pending sign-in to the second step's paths.

        It reads the firewall's own access rules, from the security
        configuration, for the paths open to anyone or to the step itself,
        and answers any other with the firewall's required handler — the one
        :meth:`create_authenticator` registered. The firewall is contributed
        to the step's own routes too, with its realm and the qualifier of the
        listener counting its codes, under its name.

        Returns:
            The qualifier the step runs under in the firewall's chain.
        """
        settings = cast("TwoFactorAuthenticatorConfig", config)
        _ = services.instance(
            TwoFactorFirewall(
                firewall_name,
                settings.realm,
                throttling=(
                    firewall_dispatcher_name(firewall_name)
                    if settings.throttling is not None
                    else None
                ),
            ),
            qualifier=firewall_name,
        )
        return (
            register_access_listener(
                services,
                builder,
                firewall_name,
                settings,
                trusted_devices=_trusts_browsers(builder),
            ),
        )


def _refuse_a_second_step_listed_twice(builder: ContainerBuilder, firewall_name: str) -> None:
    """Refuse a firewall listing the step more than once, before anything of it is registered.

    The step's answers, listeners and chain step are the firewall's own, one of
    each under names the firewall gives them: a second configuration would
    register a second set under the same names, which the container refuses
    without saying why.

    Raises:
        InvalidConfigurationError: When the firewall lists more than one
            :class:`TwoFactorAuthenticatorConfig`.
    """
    firewall = builder.get_extension_config(SecurityConfig).firewalls.get(firewall_name)
    listed = (
        0
        if firewall is None
        else sum(
            isinstance(authenticator, TwoFactorAuthenticatorConfig)
            for authenticator in firewall.authenticators
        )
    )
    if listed > 1:
        raise InvalidConfigurationError(
            f'The firewall "{firewall_name}" lists {listed} TwoFactorAuthenticatorConfig in its '
            "authenticators; a firewall runs one second step, so list one.",
        )


def _offers_backup_codes(builder: ContainerBuilder) -> bool:
    """Tell whether the deployment offers backup codes.

    Read off the bundle's configuration; an application wiring the step
    without the bundle has no manager of the codes, and so offers none.
    """
    if not bundle_active(builder, "two_factor"):
        return False

    return builder.get_extension_config(TwoFactorConfig).backup_codes.enabled


def _trusts_browsers(builder: ContainerBuilder) -> bool:
    """Tell whether the deployment lets users trust a browser.

    Read off the bundle's configuration; an application wiring the step
    without the bundle has no manager of the trusted browsers, and so trusts
    none.
    """
    if not bundle_active(builder, "two_factor"):
        return False

    return builder.get_extension_config(TwoFactorConfig).trusted_device.enabled


def _register_authenticator(  # noqa: PLR0913 -- the firewall, its settings and answers, and the two features its wiring reads
    services: ServiceConfigurator,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
    handlers: Mapping[str, object],
    *,
    clock_active: bool,
    trusted_devices: bool,
) -> ServiceKey:
    """Register the authenticator over the firewall's answers.

    Built per request: it reads the pending sign-in off the request's storage.
    With the clock bundle active, a pending sign-in's age is measured on the
    application's clock — the one its start was read from; without it, on the
    system clock. With ``trusted_devices``, a submission asking to trust the
    browser carries the badge saying so.
    """

    def two_factor_authenticator(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        token_storage: TokenStorageInterface,
        event_dispatcher: EventDispatcherInterface,
        http_utils: HttpUtils,
        success_handler: object,
        failure_handler: object,
        authentication_required_handler: object,
        clock: ClockInterface | None = None,
    ) -> TwoFactorAuthenticator:
        return TwoFactorAuthenticator(
            token_storage,
            event_dispatcher,
            http_utils,
            success_handler=cast("AuthenticationSuccessHandlerInterface", success_handler),
            failure_handler=cast("AuthenticationFailureHandlerInterface", failure_handler),
            authentication_required_handler=cast(
                "AuthenticationRequiredHandlerInterface",
                authentication_required_handler,
            ),
            firewall_name=firewall_name,
            check_path=settings.check_path,
            post_only=settings.post_only,
            auth_code_parameter_name=settings.auth_code_parameter_name,
            multi_factor=settings.multi_factor,
            pending_lifetime=settings.pending_lifetime,
            enable_csrf=settings.enable_csrf,
            csrf_parameter=settings.csrf_parameter,
            csrf_token_id=settings.csrf_token_id,
            trusted_devices=trusted_devices,
            trusted_parameter_name=settings.trusted_parameter_name,
            remember_me_sets_trusted=settings.remember_me_sets_trusted,
            clock=clock,
        )

    annotations: dict[str, object] = {
        "token_storage": TokenStorageInterface,
        "event_dispatcher": EventDispatcherInterface,
        "http_utils": HttpUtils,
        **handlers,
        "return": TwoFactorAuthenticator,
    }
    if clock_active:
        annotations["clock"] = ClockInterface
    two_factor_authenticator.__annotations__ = annotations
    return services.set(
        named_factory(two_factor_authenticator, f"two_factor_authenticator_{firewall_name}"),
        qualifier=firewall_name,
        lifetime="scoped",
    ).key

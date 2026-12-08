"""Registering the chain step a firewall's second step adds to its firewall."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, bundle_active, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_http_kernel.bridge import StarletteHttpFactoryInterface
from xtr_security.bundle import SecurityConfig
from xtr_security_core.authentication.token.storage.token_storage_interface import (
    TokenStorageInterface,
)
from xtr_security_http.access_map import AccessMap
from xtr_security_http.firewall.firewall_listener_interface import FirewallListenerInterface
from xtr_security_http.http_utils import HttpUtils

from xtr_security_two_factor.authorization.two_factor_access_decider import (
    TwoFactorAccessDecider,
)
from xtr_security_two_factor.firewall.two_factor_access_listener import TwoFactorAccessListener
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

from ._handler_wiring import handler_annotations

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
        AuthenticationRequiredHandlerInterface,
    )
    from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
        TwoFactorAuthenticatorConfig,
    )

__all__ = ["register_access_listener"]


def register_access_listener(
    services: ServiceConfigurator,
    builder: ContainerBuilder,
    firewall_name: str,
    settings: TwoFactorAuthenticatorConfig,
    *,
    trusted_devices: bool = False,
) -> str:
    """Register the step holding a pending sign-in to its firewall's paths; return its qualifier.

    The step reads the firewall's own access rules — the ones its access step
    decides with, gathered here the same way from the security configuration —
    for the paths open to anyone or to the step itself, deciding none of them,
    and lets the firewall's logout path through whatever they ask. It answers
    a path that waits for the second factor with the firewall's required
    handler, the very service the authenticator is handed. Built per request:
    it reads the pending sign-in off the request's storage. With the clock
    bundle active, a pending sign-in's age is measured on the application's
    clock; without it, on the system clock. With ``trusted_devices``, the
    code form it parks offers to trust the browser when the manager lets the
    user — the manager reached through a locator, built only for a pending
    sign-in: one that cannot be built, its secret unset, must not keep the
    login page from being served.
    """
    security = builder.get_extension_config(SecurityConfig)
    access_map = AccessMap()
    for rule in security.access_control:
        if rule.firewall in (None, firewall_name):
            access_map.add(rule.to_matcher(), rule.attribute, rule.channel)
    logout = security.firewalls[firewall_name].logout
    logout_path = logout.path if logout is not None else None
    qualifier = f"{firewall_name}#two_factor_access_listener"

    def two_factor_access_listener(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        token_storage: TokenStorageInterface,
        authentication_required_handler: object,
        event_dispatcher: EventDispatcherInterface,
        http_utils: HttpUtils,
        bridge: StarletteHttpFactoryInterface,
        clock: ClockInterface | None = None,
        trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface] | None = None,
    ) -> TwoFactorAccessListener:
        trusted_device_manager = (
            None
            if trusted_device_managers is None
            else trusted_device_manager_on_first_use(trusted_device_managers)
        )
        return TwoFactorAccessListener(
            token_storage,
            TwoFactorAccessDecider(access_map, http_utils, logout_path=logout_path),
            cast("AuthenticationRequiredHandlerInterface", authentication_required_handler),
            event_dispatcher,
            http_utils=http_utils,
            bridge=bridge,
            firewall_name=firewall_name,
            check_path=settings.check_path,
            auth_form_path=settings.auth_form_path,
            pending_lifetime=settings.pending_lifetime,
            auth_code_parameter_name=settings.auth_code_parameter_name,
            trusted_parameter_name=settings.trusted_parameter_name,
            csrf_parameter=settings.csrf_parameter,
            csrf_token_id=settings.csrf_token_id if settings.enable_csrf else None,
            logout_path=logout_path,
            realm=settings.realm,
            multi_factor=settings.multi_factor,
            trusted_device_manager=trusted_device_manager,
            clock=clock,
        )

    annotations: dict[str, object] = {
        "token_storage": TokenStorageInterface,
        "authentication_required_handler": handler_annotations(firewall_name, settings)[
            "authentication_required_handler"
        ],
        "event_dispatcher": EventDispatcherInterface,
        "http_utils": HttpUtils,
        "bridge": StarletteHttpFactoryInterface,
        "return": TwoFactorAccessListener,
    }
    if bundle_active(builder, "clock"):
        annotations["clock"] = ClockInterface
    if trusted_devices:
        annotations["trusted_device_managers"] = ServiceLocator[TrustedDeviceManagerInterface]
    two_factor_access_listener.__annotations__ = annotations
    _ = services.set(
        named_factory(two_factor_access_listener, f"two_factor_access_listener_{firewall_name}"),
        qualifier=qualifier,
        lifetime="scoped",
    )
    services.alias(
        FirewallListenerInterface,
        TwoFactorAccessListener,
        alias_qualifier=qualifier,
        target_qualifier=qualifier,
    )
    return qualifier

"""The xtr-csp bundle: the policy and the security headers, written on every response.

An application listing :class:`CspBundle` gets a
:class:`~xtr_csp.policy_context.PolicyContext` per request — the nonce and
the hashes its page asks for — and, for each header its :class:`CspConfig`
sets, the response listener writing it. Nothing is configured by default, so
nothing is written: a policy only the application knows the pages of could
break every one of them.

The headers are written through the HTTP kernel's response event, so every
response the kernel answers carries them, an unhandled failure's included.
"""

from __future__ import annotations

from typing import Final, Literal, final, override

from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    ServiceConfigurator,
    as_bundle,
    required_bundle,
)
from xtr_event_dispatcher.bundle import LISTENER_TAG
from xtr_http_kernel import ResponseEvent

from xtr_csp.event_listener.clickjacking_listener import ClickjackingListener
from xtr_csp.event_listener.content_security_policy_listener import PRIORITY
from xtr_csp.event_listener.content_type_listener import ContentTypeListener
from xtr_csp.event_listener.cross_origin_isolation_listener import CrossOriginIsolationListener
from xtr_csp.event_listener.permissions_policy_listener import PermissionsPolicyListener
from xtr_csp.event_listener.referrer_policy_listener import ReferrerPolicyListener
from xtr_csp.nonce_generator import NonceGenerator
from xtr_csp.policy import Policy
from xtr_csp.policy_context import PolicyContext
from xtr_csp.policy_headers import PolicyHeaders
from xtr_csp.sha_computer import ShaComputer

from .csp_config import CspConfig

__all__ = ["CspBundle"]

#: The module whose function writes the policy: scanned in, so the container
#: fills the request's policy context on every call.
_POLICY_LISTENER: Final = "xtr_csp.event_listener.content_security_policy_listener"


@final
@required_bundle("xtr_http_kernel.bundle:HttpKernelBundle")
@as_bundle("csp", config=CspConfig)
class CspBundle(Bundle[CspConfig]):
    """Turns a :class:`CspConfig` into the listeners writing each header it sets.

    The HTTP kernel is named by its ``"module:Class"`` string, so the kernel
    imports it as it resolves the bundles and reports it by name when it is
    missing.
    """

    __slots__ = ()

    @override
    def load_extension(
        self,
        config: CspConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register the request's policy context, and a listener for each header configured.

        The context is always there, so a template may ask for the nonce
        whatever is configured. The policy is written only when either policy
        sets a directive, by a function rather than a service: the dispatcher
        keeps a listener service for the application's life, and the context
        it reads belongs to one request.
        """
        _ = services.set(_policy_context, lifetime="scoped").set_argument(
            "hash_algorithm", config.hash_algorithm
        )
        if config.enforce or config.report:
            _ = services.set(PolicyHeaders).set_arguments(
                {
                    "enforce": Policy.from_mapping(config.enforce).directives,
                    "report": Policy.from_mapping(config.report).directives,
                    "hosts": config.hosts,
                    "content_types": config.content_types,
                    "reporting_endpoints": dict(config.reporting_endpoints),
                }
            )
            services.load(_POLICY_LISTENER)
        _register_header_listeners(config, services)


def _register_header_listeners(config: CspConfig, services: ServiceConfigurator) -> None:
    """Register the listener of each header ``config`` sets, and of none it leaves unset."""
    listeners: list[tuple[type, dict[str, object]]] = []
    if config.clickjacking.paths:
        listeners.append((ClickjackingListener, {"paths": dict(config.clickjacking.paths)}))
    if config.content_type_nosniff:
        listeners.append((ContentTypeListener, {}))
    if config.referrer_policy:
        listeners.append((ReferrerPolicyListener, {"policies": config.referrer_policy}))
    if config.permissions_policy:
        listeners.append((PermissionsPolicyListener, {"policies": dict(config.permissions_policy)}))
    if config.cross_origin_isolation.paths:
        paths = {
            pattern: dict(path.headers())
            for pattern, path in config.cross_origin_isolation.paths.items()
        }
        listeners.append((CrossOriginIsolationListener, {"paths": paths}))
    for listener, arguments in listeners:
        _ = (
            services.set(listener)
            .set_arguments(arguments)
            .add_tag(LISTENER_TAG, event=ResponseEvent, method="on_response", priority=PRIORITY)
        )


def _policy_context(hash_algorithm: Literal["sha256", "sha384", "sha512"]) -> PolicyContext:
    """Provide the request's policy context, hashing inline code with ``hash_algorithm``."""
    return PolicyContext(NonceGenerator(), ShaComputer(hash_algorithm))

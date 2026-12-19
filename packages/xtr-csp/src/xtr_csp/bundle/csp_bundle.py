"""The xtr-csp bundle: the policy and the security headers, written on every response.

An application listing :class:`CspBundle` gets a
:class:`~xtr_csp.policy_context.PolicyContext` per request — the nonce and
the hashes its page asks for — and, for each header its :class:`CspConfig`
sets, the response listener writing it. Nothing is configured by default, so
nothing is written: a policy only the application knows the pages of could
break every one of them.

The headers are written through the HTTP kernel's response event, so every
response the kernel answers carries them, an unhandled failure's included.

The violation report endpoint is always there, for the application's routes
file to include: its controller and the noise filter it asks, logging on the
``csp`` channel while the logging bundle is active.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Final, Literal, cast, final, override

from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    ServiceConfigurator,
    ServiceLocator,
    alias_by_priority,
    as_bundle,
    bundle_active,
    required_bundle,
)
from xtr_event_dispatcher.bundle import LISTENER_TAG
from xtr_http_kernel import ResponseEvent
from xtr_logging_contracts import Level, NullLogger

from xtr_csp.controller.content_security_policy_controller import (
    LOG_CHANNEL,
    ContentSecurityPolicyController,
)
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
from xtr_csp.violation.filter import CustomRulesNoiseDetector, Filter, NoiseDetectorInterface

from .csp_config import CspConfig
from .report_endpoint_config import ReportEndpointConfig

__all__ = ["REPORT_FILTER_TAG", "CspBundle"]

REPORT_FILTER_TAG: Final = "csp.report_filter"
"""The tag of a noise detector the report endpoint asks; an optional ``priority``, higher first.

Tag a service implementing
:class:`~xtr_csp.violation.filter.NoiseDetectorInterface` with it, and every
report the endpoint receives is put to it too.
"""

#: The module whose function writes the policy: scanned in, so the container
#: fills the request's policy context on every call.
_POLICY_LISTENER: Final = "xtr_csp.event_listener.content_security_policy_listener"

#: The package of the report endpoint's route resource, for a routes file to include.
_ROUTING: Final = "xtr_csp.routing"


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
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        """Declare the ``csp`` logging channel, when logging is active."""
        if bundle_active(builder, "logging"):
            builder.prepend_extension_config("logging", _add_csp_channel)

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

        The report endpoint is always registered, and served once a routes
        file includes it; without the logging bundle its reports are logged
        nowhere.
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
        _register_report_endpoint(
            config.report_endpoint, services, logged=bundle_active(builder, "logging")
        )
        services.load(_ROUTING)

    @override
    def process(self, builder: ContainerBuilder) -> None:
        """Hand the report filter every tagged noise detector, highest priority first.

        Runs after every bundle loaded, so a detector the application tags is
        read like the bundle's own.

        Raises:
            InvalidDefinitionError: When a tag's ``priority`` is not an integer.
        """
        names = alias_by_priority(builder, REPORT_FILTER_TAG, NoiseDetectorInterface)
        _ = builder.get_definition(Filter).set_argument("names", names)


def _register_report_endpoint(
    config: ReportEndpointConfig, services: ServiceConfigurator, *, logged: bool
) -> None:
    """Register the report endpoint's controller and filter, with the detectors ``config`` asks.

    Without the logging bundle there is no ``csp`` channel to log on, and the
    controller is handed a logger writing nowhere.
    """
    for detector in config.noise_detectors():
        _ = services.set(detector).add_tag(REPORT_FILTER_TAG)
    if config.dismiss:
        _ = (
            services.set(CustomRulesNoiseDetector)
            .set_argument("dismiss", dict(config.dismiss))
            .add_tag(REPORT_FILTER_TAG)
        )
    _ = services.set(_report_filter)
    controller = services.set(ContentSecurityPolicyController).set_argument(
        "log_level", Level.from_name(config.log_level)
    )
    if not logged:
        _ = controller.set_argument("logger", NullLogger())


async def _report_filter(
    noise_detectors: ServiceLocator[NoiseDetectorInterface], names: Sequence[str]
) -> Filter:
    """Provide the report filter, asking every tagged detector in turn.

    Args:
        noise_detectors: The tagged detectors, built only when this is.
        names: Their qualifiers, highest priority first — written by the
            bundle's ``process`` hook.
    """
    return Filter([await noise_detectors.get(name) for name in names])


def _add_csp_channel(config: object) -> object:
    """Declare the ``csp`` channel through the logging config's own ``with_channels``.

    Duck-typed: this package depends on the logging contracts only, never on
    xtr-logging, so it asks the config it is handed rather than importing its
    type.
    """
    with_channels = cast("Callable[[str], object] | None", getattr(config, "with_channels", None))
    return with_channels(LOG_CHANNEL) if with_channels is not None else config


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

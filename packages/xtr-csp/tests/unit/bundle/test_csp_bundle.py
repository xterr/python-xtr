from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    NoConfig,
    ServiceConfigurator,
    as_bundle,
    bundle_active,
)
from xtr_dependency_injection.testing import assert_zero_config
from xtr_event_dispatcher import EventDispatcherInterface
from xtr_http_kernel import ResponseEvent
from xtr_http_message import ServerRequest
from xtr_logging.bundle import LoggingBundle
from xtr_logging_contracts import Level, LoggerInterface, NullLogger

from xtr_csp import PolicyContext, PolicyHeaders
from xtr_csp.bundle import REPORT_FILTER_TAG, CspBundle, CspConfig, ReportEndpointConfig
from xtr_csp.controller import LOG_CHANNEL, ContentSecurityPolicyController
from xtr_csp.exception import InvalidConfigurationError
from xtr_csp.violation import Report
from xtr_csp.violation.filter import Filter, NoiseDetectorInterface

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

# Every listener the bundle can register, as the dispatcher names it.
OURS = (
    "write_content_security_policy",
    "ClickjackingListener",
    "ContentTypeListener",
    "ReferrerPolicyListener",
    "PermissionsPolicyListener",
    "CrossOriginIsolationListener",
)

REQUEST = ServerRequest("POST", "https://shop.example.com/_csp/report")
EXTENSION = Report(blocked_uri="chrome-extension://abcdef/x.js", effective_directive="script-src")
INJECTED = Report(blocked_uri="inline", effective_directive="script-src", script_sample="var fake")
DISMISSED = Report(blocked_uri="https://ads.example/x.js", effective_directive="script-src")
GENUINE = Report(blocked_uri="https://evil.example/a.js", effective_directive="script-src")


@final
class _EveryReport(NoiseDetectorInterface):
    """An application's own detector, telling every report is noise."""

    @override
    def match(self, report: Report, request: ServerRequestInterface) -> bool:
        return True


def _kernel(package: str) -> Kernel:
    return Kernel(package, env="test", bundles={CspBundle: {"all": True}}, resources=(package,))


def _configured(
    report_endpoint: ReportEndpointConfig,
    *bundles: type[AnyBundle],
    detector: type[NoiseDetectorInterface] | None = None,
) -> Kernel:
    """A kernel of the bundle with ``report_endpoint``, beside ``bundles`` and ``detector``."""

    @as_bundle("csp_test")
    class Configuring(Bundle[NoConfig]):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(
                CspConfig, lambda _: CspConfig(report_endpoint=report_endpoint)
            )

        @override
        def load_extension(
            self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
        ) -> None:
            if detector is not None:
                _ = services.set(detector).add_tag(REPORT_FILTER_TAG)

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        CspBundle: {"all": True},
        Configuring: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_csp.bundle", env="test", bundles=listed, resources=())


async def _filtered(kernel: Kernel, *reports: Report) -> list[bool]:
    """Return, for each of ``reports``, whether the kernel's filter drops it."""
    async with await kernel.boot() as booted:
        report_filter = await booted.container.get(Filter)
    return [report_filter.filter(report, REQUEST) for report in reports]


async def _registered(package: str) -> list[str]:
    """Return which of the bundle's listeners hear the response event, in the order they run."""
    async with await _kernel(package).boot() as booted:
        dispatcher = await booted.container.get(EventDispatcherInterface)
        listeners = [repr(listener) for listener in dispatcher.get_listeners(ResponseEvent)]
    return [name for listener in listeners for name in OURS if name in listener]


async def test_it_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(CspBundle)


async def test_a_value_no_header_can_carry_fails_the_build_not_the_responses() -> None:
    @as_bundle("csp_unsafe")
    class Configuring(Bundle[NoConfig]):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(
                CspConfig,
                lambda _: CspConfig(reporting_endpoints={"csp": "/r\r\nSet-Cookie: x=1"}),
            )

    bundles: dict[type[AnyBundle], dict[str, bool]] = {
        CspBundle: {"all": True},
        Configuring: {"all": True},
    }
    kernel = Kernel("xtr_csp.bundle", env="test", bundles=bundles, resources=())

    with pytest.raises(InvalidConfigurationError) as caught:
        _ = await kernel.boot()

    assert caught.value.setting == "reporting_endpoints"


async def test_with_no_configuration_no_listener_is_registered() -> None:
    assert await _registered("xtr_csp.bundle") == []


async def test_with_no_configuration_no_policy_is_held() -> None:
    async with await _kernel("xtr_csp.bundle").boot() as booted:
        assert not booted.container.has(PolicyHeaders)


async def test_the_policy_context_is_there_whatever_is_configured() -> None:
    async with await _kernel("xtr_csp.bundle").boot() as booted:
        assert booted.container.has(PolicyContext)


async def test_every_configured_header_gets_its_listener() -> None:
    assert sorted(await _registered("tests.fixtures.app_csp")) == sorted(OURS)


async def test_a_policy_alone_registers_the_policy_listener_alone() -> None:
    assert await _registered("tests.fixtures.app_csp_html") == ["write_content_security_policy"]


async def test_a_configured_policy_is_held() -> None:
    async with await _kernel("tests.fixtures.app_csp_html").boot() as booted:
        assert booted.container.has(PolicyHeaders)


async def test_the_report_endpoint_is_there_whatever_is_configured() -> None:
    async with await _kernel("xtr_csp.bundle").boot() as booted:
        controller = await booted.container.get(ContentSecurityPolicyController)

    assert isinstance(controller, ContentSecurityPolicyController)


async def test_by_default_extension_noise_and_injected_scripts_are_dropped() -> None:
    kernel = _configured(ReportEndpointConfig())

    assert await _filtered(kernel, EXTENSION, INJECTED, GENUINE) == [True, True, False]


async def test_a_detector_left_out_of_the_filters_drops_nothing() -> None:
    kernel = _configured(ReportEndpointConfig(filters=("injected_scripts",)))

    assert await _filtered(kernel, EXTENSION, INJECTED) == [False, True]


async def test_a_dismissed_domain_is_dropped() -> None:
    kernel = _configured(ReportEndpointConfig(filters=(), dismiss={"ads.example": ("*",)}))

    assert await _filtered(kernel, DISMISSED, GENUINE) == [True, False]


async def test_a_detector_the_application_tags_is_asked_too() -> None:
    kernel = _configured(ReportEndpointConfig(filters=()), detector=_EveryReport)

    assert await _filtered(kernel, GENUINE) == [True]


async def test_reports_are_logged_on_the_csp_channel() -> None:
    async with await _configured(ReportEndpointConfig(), LoggingBundle).boot() as booted:
        controller = await booted.container.get(ContentSecurityPolicyController)
        channel = await booted.container.get(LoggerInterface, LOG_CHANNEL)

    assert controller._logger is channel


async def test_reports_are_logged_at_the_configured_level() -> None:
    async with await _configured(ReportEndpointConfig(log_level="warning")).boot() as booted:
        controller = await booted.container.get(ContentSecurityPolicyController)

    assert controller._log_level == Level.WARNING


async def test_without_the_logging_bundle_reports_are_logged_nowhere(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Installed in the workspace, xtr-logging is brought along by the HTTP kernel bundle's
    # optional peers; the bundle is told it is not active instead.
    def without_logging(builder: ContainerBuilder, name: str) -> bool:
        return name != "logging" and bundle_active(builder, name)

    monkeypatch.setattr("xtr_csp.bundle.csp_bundle.bundle_active", without_logging)

    async with await _configured(ReportEndpointConfig()).boot() as booted:
        controller = await booted.container.get(ContentSecurityPolicyController)

    assert isinstance(controller._logger, NullLogger)

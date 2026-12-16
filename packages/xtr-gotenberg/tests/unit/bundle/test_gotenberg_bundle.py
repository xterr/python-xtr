"""The gotenberg bundle builds unconfigured, and wires what its configuration describes."""

from __future__ import annotations

import os
import re
from typing import TYPE_CHECKING, Final, override

import pytest
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    as_bundle,
    bundle_active,
    env,
)
from xtr_dependency_injection.exception import (
    MissingEnvironmentVariableError,
    ServiceResolutionError,
)
from xtr_dependency_injection.testing import assert_zero_config
from xtr_http_client import MockHttpClient, MockResponse
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig
from xtr_jinja import TemplateRendererInterface
from xtr_jinja.bundle import JinjaBundle
from xtr_logging.bundle import LoggingBundle
from xtr_logging_contracts import LoggerInterface

from xtr_gotenberg import (
    Gotenberg,
    GotenbergInterface,
    GotenbergPdf,
    GotenbergPdfInterface,
    GotenbergScreenshot,
    GotenbergScreenshotInterface,
)
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.bundle import (
    GOTENBERG_CHANNEL,
    DefaultOptionsConfig,
    GotenbergBundle,
    GotenbergConfig,
    HtmlPdfOptionsConfig,
    PdfDefaultOptionsConfig,
    WebhookConfig,
)
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.exception import GotenbergRuntimeError, InvalidBuilderConfigurationError
from xtr_gotenberg.version import CheckedVersionFetcher
from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_dependency_injection.kernel import BootedKernel
    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

_BASE: Final = "http://gotenberg.test:3000/"
_MOCKED: Final = HttpClientConfig(
    mock_response_factory=True,
    scoped_clients={"gotenberg": ScopedClientConfig(base_uri=_BASE)},
)
_PDF: Final = b"%PDF-1.7"


def _kernel(
    config: GotenbergConfig | None = None,
    *bundles: type[AnyBundle],
    http_client: HttpClientConfig = _MOCKED,
    environ: Mapping[str, str] | None = None,
) -> Kernel:
    """A kernel of the gotenberg bundle, configured with ``config``, beside ``bundles``."""

    def configured(default: GotenbergConfig) -> GotenbergConfig:
        return default if config is None else config

    @as_bundle("gotenberg_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(HttpClientConfig, lambda _: http_client)
            builder.prepend_extension_config(GotenbergConfig, configured)

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        GotenbergBundle: {"all": True},
        Configuring: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_gotenberg", env="test", bundles=listed, resources=(), environ=environ)


async def _requested(booted: BootedKernel, *answers: MockResponse) -> list[tuple[str, str]]:
    """Answer the next requests with ``answers``; return each request as it is made."""
    requested: list[tuple[str, str]] = []
    scripted = list(answers)

    def answer(method: str, url: str, _options: RequestOptions) -> MockResponse:
        requested.append((method, url))
        return scripted.pop(0)

    (await booted.container.get(MockHttpClient)).set_response_factory(answer)
    return requested


async def _html_pdf(booted: BootedKernel) -> None:
    """Make one PDF from an HTML page, through the container's facade."""
    gotenberg = await booted.container.get(GotenbergInterface)
    _ = await gotenberg.pdf().html().content_raw("<h1>Invoice</h1>").generate()


async def test_it_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(GotenbergBundle)


async def test_making_its_services_sends_no_request_and_looks_for_no_asset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    looked_for: list[str | os.PathLike[str]] = []

    def resolve(_formatter: AssetBaseDirFormatter, path: str | os.PathLike[str]) -> str:
        looked_for.append(path)
        return os.fspath(path)

    monkeypatch.setattr(AssetBaseDirFormatter, "resolve", resolve)

    async with await _kernel().boot() as booted:
        _ = await booted.container.get(GotenbergInterface)
        requests = (await booted.container.get(MockHttpClient)).get_requests_count()

    assert (requests, looked_for) == (0, [])


async def test_a_document_is_made_by_the_server_of_the_scoped_client() -> None:
    async with await _kernel().boot() as booted:
        requested = await _requested(booted, MockResponse(b"9.14.0"), MockResponse(_PDF))
        await _html_pdf(booted)

    assert requested == [
        ("GET", f"{_BASE}version"),
        ("POST", f"{_BASE}forms/chromium/convert/html"),
    ]


async def test_the_server_is_asked_its_version_once_for_every_document() -> None:
    async with await _kernel().boot() as booted:
        requested = await _requested(
            booted, MockResponse(b"9.14.0"), MockResponse(_PDF), MockResponse(_PDF)
        )
        await _html_pdf(booted)
        await _html_pdf(booted)

    assert [method for method, _ in requested] == ["GET", "POST", "POST"]


async def test_a_configured_version_is_never_asked_for() -> None:
    async with await _kernel(GotenbergConfig(version="9.14.0")).boot() as booted:
        requested = await _requested(booted, MockResponse(_PDF))
        await _html_pdf(booted)

    assert requested == [("POST", f"{_BASE}forms/chromium/convert/html")]


async def test_gotenberg_is_reached_through_the_scoped_client_the_configuration_names() -> None:
    http_client = HttpClientConfig(
        mock_response_factory=True,
        scoped_clients={
            "gotenberg": ScopedClientConfig(base_uri=_BASE),
            "pdf": ScopedClientConfig(base_uri="http://pdf.test/"),
        },
    )
    kernel = _kernel(GotenbergConfig(http_client="pdf", version="9.14.0"), http_client=http_client)

    async with await kernel.boot() as booted:
        requested = await _requested(booted, MockResponse(_PDF))
        await _html_pdf(booted)

    assert requested == [("POST", "http://pdf.test/forms/chromium/convert/html")]


@pytest.mark.parametrize(
    "service", [GotenbergInterface, GotenbergPdfInterface, GotenbergClientInterface]
)
async def test_without_its_scoped_client_gotenberg_is_refused_before_any_request(
    service: type[object],
) -> None:
    kernel = _kernel(http_client=HttpClientConfig(mock_response_factory=True))

    async with await kernel.boot() as booted:
        with pytest.raises(ServiceResolutionError) as refused:
            _ = await booted.container.get(service)
        requests = (await booted.container.get(MockHttpClient)).get_requests_count()

    cause = refused.value.__cause__
    assert isinstance(cause, GotenbergRuntimeError)
    assert re.search(r'"gotenberg".*GOTENBERG_DSN', str(cause)) is not None
    assert requests == 0


async def test_a_missing_scoped_client_is_named_as_the_configuration_names_it() -> None:
    kernel = _kernel(GotenbergConfig(http_client="pdf"))

    async with await kernel.boot() as booted:
        with pytest.raises(ServiceResolutionError) as refused:
            _ = await booted.container.get(GotenbergInterface)

    assert '"pdf"' in str(refused.value.__cause__)


async def test_the_webhooks_are_the_configured_ones_read_from_the_environment() -> None:
    config = GotenbergConfig(
        webhooks={"billing": WebhookConfig(env("BILLING_SUCCESS"), env("BILLING_EVENTS"))}
    )
    environ = {
        "BILLING_SUCCESS": "https://hooks.test/file",
        "BILLING_EVENTS": "https://hooks.test/e",
    }

    async with await _kernel(config, environ=environ).boot() as booted:
        registry = await booted.container.get(WebhookConfigurationRegistryInterface)
        webhook = await registry.get("billing")

    assert (webhook.success_url, webhook.events_url) == (
        "https://hooks.test/file",
        "https://hooks.test/e",
    )


_UNSET_WEBHOOK: Final = GotenbergConfig(
    version="9.14.0",
    webhooks={
        "billing": WebhookConfig(env("BILLING_SUCCESS"), env("BILLING_EVENTS")),
        "reports": WebhookConfig("https://hooks.test/r", "https://hooks.test/re"),
    },
)
"""A configuration whose ``billing`` webhook reads variables the tests leave unset."""


async def test_a_webhook_whose_variables_are_unset_keeps_no_document_from_being_made() -> None:
    async with await _kernel(_UNSET_WEBHOOK, environ={}).boot() as booted:
        requested = await _requested(booted, MockResponse(_PDF))
        await _html_pdf(booted)

    assert requested == [("POST", f"{_BASE}forms/chromium/convert/html")]


async def test_a_webhook_is_read_when_a_builder_first_sends_to_it() -> None:
    async with await _kernel(_UNSET_WEBHOOK, environ={}).boot() as booted:
        requested = await _requested(booted, MockResponse(b"", {"http_code": 204}))
        gotenberg = await booted.container.get(GotenbergInterface)
        builder = gotenberg.pdf().html().content_raw("<h1>Report</h1>")
        _ = await builder.webhook_configuration("reports").generate_async()

    assert requested == [("POST", f"{_BASE}forms/chromium/convert/html")]


async def test_a_webhook_whose_variables_are_unset_fails_the_request_naming_it() -> None:
    async with await _kernel(_UNSET_WEBHOOK, environ={}).boot() as booted:
        requested = await _requested(booted)
        gotenberg = await booted.container.get(GotenbergInterface)
        builder = gotenberg.pdf().html().content_raw("<h1>Invoice</h1>")
        with pytest.raises(ServiceResolutionError) as refused:
            _ = await builder.webhook_configuration("billing").generate_async()

    assert isinstance(refused.value.__cause__, MissingEnvironmentVariableError)
    assert "BILLING_SUCCESS" in str(refused.value.__cause__)
    assert requested == []


async def test_every_new_builder_starts_from_the_configured_defaults() -> None:
    defaults = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(html=HtmlPdfOptionsConfig(landscape=True))
    )

    async with await _kernel(GotenbergConfig(default_options=defaults)).boot() as booted:
        gotenberg_pdf = await booted.container.get(GotenbergPdfInterface)

    assert gotenberg_pdf.html().build_payload().body["landscape"] == "true"


async def test_an_asset_is_found_in_a_configured_directory(tmp_path: Path) -> None:
    logo = tmp_path / "logo.png"
    _ = logo.write_bytes(b"\x89PNG")

    async with await _kernel(GotenbergConfig(assets_directory=(str(tmp_path),))).boot() as booted:
        formatter = await booted.container.get(AssetBaseDirFormatter)

    assert formatter.resolve("logo.png") == str(logo)


async def test_a_relative_asset_directory_is_read_from_the_project_directory() -> None:
    async with await _kernel(GotenbergConfig(assets_directory=("assets",))).boot() as booted:
        formatter = await booted.container.get(AssetBaseDirFormatter)
        project_dir = str(booted.container.get_parameter("kernel.project_dir"))

    with pytest.raises(InvalidBuilderConfigurationError, match="searched") as missing:
        _ = formatter.resolve("missing.png")

    assert repr(f"{project_dir}/assets") in str(missing.value)


async def test_pages_are_rendered_by_the_jinja_bundle_when_it_is_active() -> None:
    async with await _kernel(None, JinjaBundle).boot() as booted:
        gotenberg_pdf = await booted.container.get(GotenbergPdf)
        renderer = await booted.container.get(TemplateRendererInterface)

    assert gotenberg_pdf._template_renderer is renderer


async def test_without_the_jinja_bundle_no_page_is_rendered_from_a_template() -> None:
    async with await _kernel().boot() as booted:
        gotenberg_screenshot = await booted.container.get(GotenbergScreenshot)

    assert gotenberg_screenshot._template_renderer is None


async def test_the_builders_and_the_version_check_log_to_their_own_channel() -> None:
    async with await _kernel(None, LoggingBundle).boot() as booted:
        gotenberg_pdf = await booted.container.get(GotenbergPdf)
        version_fetcher = await booted.container.get(CheckedVersionFetcher)
        channel = await booted.container.get(LoggerInterface, GOTENBERG_CHANNEL)

    assert (gotenberg_pdf._logger, version_fetcher._logger) == (channel, channel)


async def test_without_the_logging_bundle_nothing_is_logged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Installed in the workspace, xtr-logging is brought along by the bundles the HTTP
    # client bundle requires; the bundle is told it is not active instead.
    def without_logging(builder: ContainerBuilder, name: str) -> bool:
        return name != "logging" and bundle_active(builder, name)

    monkeypatch.setattr("xtr_gotenberg.bundle.gotenberg_bundle.bundle_active", without_logging)

    async with await _kernel().boot() as booted:
        gotenberg_pdf = await booted.container.get(GotenbergPdf)
        version_fetcher = await booted.container.get(CheckedVersionFetcher)

    assert (gotenberg_pdf._logger, version_fetcher._logger) == (None, None)


async def test_the_facade_hands_out_the_container_s_builder_facades() -> None:
    async with await _kernel().boot() as booted:
        gotenberg = await booted.container.get(GotenbergInterface)
        gotenberg_pdf = await booted.container.get(GotenbergPdfInterface)
        gotenberg_screenshot = await booted.container.get(GotenbergScreenshotInterface)

    assert isinstance(gotenberg, Gotenberg)
    assert (gotenberg.pdf(), gotenberg.screenshot()) == (gotenberg_pdf, gotenberg_screenshot)

"""The panel is registered, and the client traced into it, while the http kernel profiles."""

from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING, Final, cast, override

import pytest
from xtr_dependency_injection import Bundle, Kernel, as_bundle
from xtr_http_client import MockHttpClient, MockResponse
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig
from xtr_http_kernel.bundle import HttpKernelBundle, HttpKernelConfig, ProfilerConfig
from xtr_http_kernel.data_collector import ProfiledRequest
from xtr_http_kernel.profiler import Profiler
from xtr_http_message import ServerRequest

from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.bundle import GotenbergBundle, GotenbergConfig
from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface
from xtr_gotenberg.data_collector import GotenbergDataCollector, TraceableGotenbergClient

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_dependency_injection import ContainerBuilder
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

_PROFILED: Final = ProfiledRequest(ServerRequest("GET", "/"), 200, {}, {})
_MOCKED: Final = HttpClientConfig(
    mock_response_factory=True,
    scoped_clients={"gotenberg": ScopedClientConfig(base_uri="http://gotenberg.test:3000/")},
)


def _kernel(profiles: Path, *, profiling: bool | None) -> Kernel:
    """A kernel of the gotenberg bundle; with the http kernel's, its profiler on or off.

    ``None`` lists no http kernel bundle at all.
    """

    @as_bundle("gotenberg_profiler_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(HttpClientConfig, lambda _: _MOCKED)
            builder.prepend_extension_config(
                GotenbergConfig, lambda _: GotenbergConfig(version="9.14.0")
            )
            if profiling is not None:
                profiler = ProfilerConfig(enabled=profiling, storage_path=str(profiles))
                builder.prepend_extension_config(
                    HttpKernelConfig, lambda _: HttpKernelConfig(profiler=profiler)
                )

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        GotenbergBundle: {"all": True},
        Configuring: {"all": True},
    }
    if profiling is not None:
        listed[HttpKernelBundle] = {"all": True}
    return Kernel("xtr_gotenberg", env="test", bundles=listed, resources=())


async def test_with_the_profiler_on_the_panel_is_registered(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        profiler = await booted.container.get(Profiler)
        collector = await booted.container.get(GotenbergDataCollector)

        assert profiler.has("gotenberg")
        assert profiler.get("gotenberg") is collector


async def test_with_the_profiler_on_the_client_is_traced(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        client = await booted.container.get(GotenbergClientInterface)

    assert isinstance(client, TraceableGotenbergClient)


async def test_a_document_made_while_profiled_reaches_the_panel(tmp_path: Path) -> None:
    async with await _kernel(tmp_path, profiling=True).boot() as booted:
        collector = await booted.container.get(GotenbergDataCollector)
        (await booted.container.get(MockHttpClient)).set_response_factory(
            [MockResponse(b"%PDF-1.7", {"response_headers": {"Gotenberg-Version": "9.14.0"}})]
        )
        gotenberg = await booted.container.get(GotenbergInterface)

        collector.begin_request()
        _ = await gotenberg.pdf().html().content_raw("<h1>Invoice</h1>").generate()
        data = collector.late_collect(collector.collect(_PROFILED), _PROFILED)

    calls = cast("list[dict[str, object]]", data["calls"])
    assert [
        (call["builder"], call["endpoint"], call["status"], call["gotenberg_version"])
        for call in calls
    ] == [("HtmlPdfBuilder", "forms/chromium/convert/html", 200, "9.14.0")]


@pytest.mark.parametrize("profiling", [False, None], ids=["profiler off", "no http kernel"])
async def test_without_profiling_neither_the_panel_nor_the_traced_client_is_registered(
    tmp_path: Path, profiling: bool | None
) -> None:
    async with await _kernel(tmp_path, profiling=profiling).boot() as booted:
        registered = [
            booted.container.has(service)
            for service in (GotenbergDataCollector, TraceableGotenbergClient)
        ]

    assert registered == [False, False]


@pytest.mark.parametrize("profiling", [False, None], ids=["profiler off", "no http kernel"])
async def test_without_profiling_the_client_sends_untraced(
    tmp_path: Path, profiling: bool | None
) -> None:
    async with await _kernel(tmp_path, profiling=profiling).boot() as booted:
        client = await booted.container.get(GotenbergClientInterface)

    assert type(client) is GotenbergClient


def test_registering_imports_neither_the_http_kernel_nor_the_panel() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg.bundle._profiler\n"
        "print(sorted({'xtr_http_kernel', 'xtr_gotenberg.data_collector'} & set(sys.modules)))\n"
    )

    result = subprocess.run(  # noqa: S603 — a fixed program on this interpreter, no untrusted input
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "[]"

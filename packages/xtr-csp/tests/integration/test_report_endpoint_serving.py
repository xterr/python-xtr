"""A served application receiving violation reports on the endpoint its routes file includes.

Every application here is served through ``setup(app, kernel)``, so a report
reaches the endpoint as a browser's does: through the kernel's request
lifecycle, its body read through the request message the container hands the
endpoint.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from xtr_dependency_injection import Kernel
from xtr_http_kernel import setup

from tests.fixtures.app_csp_report import listeners
from tests.support.serving import serving
from xtr_csp.bundle import CspBundle

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = pytest.mark.anyio

RECEIVING = "tests.fixtures.app_csp_report"
NOT_RECEIVING = "tests.fixtures.app_csp_html"
PATH = "/_csp/report"
LEGACY = {"Content-Type": "application/csp-report"}
REPORTS = {"Content-Type": "application/reports+json"}


@pytest.fixture(autouse=True)
def _forget_what_was_heard() -> None:
    listeners.HEARD.clear()


def _application(package: str = RECEIVING) -> FastAPI:
    app = FastAPI()
    setup(
        app,
        Kernel(package, env="test", bundles={CspBundle: {"all": True}}, resources=(package,)),
    )
    return app


def _legacy(blocked_uri: str) -> bytes:
    report = {
        "document-uri": "https://served.test/",
        "violated-directive": "script-src",
        "blocked-uri": blocked_uri,
    }
    return json.dumps({"csp-report": report}).encode()


def _heard() -> list[str | None]:
    return [event.report.blocked_uri for event in listeners.HEARD]


async def test_a_legacy_report_is_accepted_and_dispatched() -> None:
    async with serving(_application()) as client:
        response = await client.post(
            PATH, content=_legacy("https://evil.example/a.js"), headers=LEGACY
        )

    assert (response.status_code, _heard()) == (204, ["https://evil.example/a.js"])


async def test_a_reporting_api_batch_is_accepted_and_each_violation_dispatched() -> None:
    batch = [
        {"type": "csp-violation", "body": {"blockedURL": "inline"}},
        {"type": "deprecation", "body": {"id": "x"}},
        {"type": "csp-violation", "body": {"blockedURL": "https://cdn.example/b.js"}},
    ]

    async with serving(_application()) as client:
        response = await client.post(PATH, content=json.dumps(batch).encode(), headers=REPORTS)

    assert (response.status_code, _heard()) == (204, ["inline", "https://cdn.example/b.js"])


async def test_a_body_that_is_not_json_is_refused() -> None:
    async with serving(_application()) as client:
        response = await client.post(PATH, content=b"not json", headers=LEGACY)

    assert (response.status_code, _heard()) == (400, [])


async def test_an_extension_s_report_is_accepted_and_dropped() -> None:
    async with serving(_application()) as client:
        response = await client.post(
            PATH, content=_legacy("chrome-extension://abcdef/x.js"), headers=LEGACY
        )

    assert (response.status_code, _heard()) == (204, [])


async def test_a_dismissed_domain_s_report_is_accepted_and_dropped() -> None:
    async with serving(_application()) as client:
        response = await client.post(
            PATH, content=_legacy("https://ads.example/x.js"), headers=LEGACY
        )

    assert (response.status_code, _heard()) == (204, [])


async def test_an_empty_report_is_refused_as_having_no_length() -> None:
    async with serving(_application()) as client:
        response = await client.post(PATH, content=b"", headers=LEGACY)

    assert response.status_code == 411


async def test_a_report_over_64_kib_is_refused_as_too_large() -> None:
    async with serving(_application()) as client:
        response = await client.post(PATH, content=b" " * 65_537, headers=LEGACY)

    assert response.status_code == 413


async def test_a_report_declared_over_64_kib_is_refused_as_too_large() -> None:
    async with serving(_application()) as client:
        response = await client.post(PATH, content=b" " * 20_000_000, headers=LEGACY)

    assert (response.status_code, _heard()) == (413, [])


async def test_a_report_sent_in_chunks_past_64_kib_is_refused_as_too_large() -> None:
    async def twenty_megabytes() -> AsyncIterator[bytes]:
        for _ in range(320):
            yield b" " * 62_500

    async with serving(_application()) as client:
        response = await client.post(PATH, content=twenty_megabytes(), headers=LEGACY)

    assert (response.request.headers.get("transfer-encoding"), response.status_code) == (
        "chunked",
        413,
    )


async def test_the_endpoint_only_takes_posts() -> None:
    async with serving(_application()) as client:
        response = await client.get(PATH)

    assert response.status_code == 405


async def test_an_application_whose_routes_leave_the_endpoint_out_does_not_serve_it() -> None:
    async with serving(_application(NOT_RECEIVING)) as client:
        response = await client.post(PATH, content=_legacy("https://evil.example/a.js"))

    assert response.status_code == 404

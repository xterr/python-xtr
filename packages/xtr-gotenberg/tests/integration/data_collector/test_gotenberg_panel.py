"""The gotenberg panel, for requests a served application made documents for.

Drives a FastAPI application through ``httpx.ASGITransport`` inside its own lifespan, with the
web profiler listed and Gotenberg answered by the mock HTTP transport, then reads each
request's profile back: as the profiler stored it, and as its ``gotenberg`` panel and toolbar
item show it.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final, cast

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_client import (
    MockHttpClient,
    MockResponse,
)
from xtr_http_client_contracts import MultipartFile
from xtr_http_kernel import setup
from xtr_http_kernel.profiler import FileProfilerStorage
from xtr_web_profiler.bundle import WebProfilerBundle

from xtr_gotenberg import (
    GotenbergInterface,  # noqa: TC001 — FastAPI reads the routes' annotations at runtime
)
from xtr_gotenberg.bundle import GotenbergBundle
from xtr_gotenberg.value_object import Cookie

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

APP: Final = "tests.fixtures.profiler_app"

_PLANTED_FOR_THE_USER: Final = "planted-user-password-7f3a"
_PLANTED_FOR_THE_CERTIFICATE: Final = "planted-certificate-password-91c2"
_PLANTED_IN_THE_WEBHOOK_HEADER: Final = "planted-webhook-header-55d0"
_PLANTED_IN_THE_COOKIE: Final = "planted-cookie-value-e8b4"
_PLANTED_IN_THE_WEBHOOK_URL: Final = "planted-webhook-url-2c61"
_PLANTED_IN_THE_PAGE_URL: Final = "planted-page-url-a09d"
_PLANTED: Final = (
    _PLANTED_FOR_THE_USER,
    _PLANTED_FOR_THE_CERTIFICATE,
    _PLANTED_IN_THE_WEBHOOK_HEADER,
    _PLANTED_IN_THE_COOKIE,
    _PLANTED_IN_THE_WEBHOOK_URL,
    _PLANTED_IN_THE_PAGE_URL,
)


def _document(file_name: str) -> MockResponse:
    """Gotenberg's answer with the file ``file_name``, as the mock transport gives it."""
    return MockResponse(
        b"%PDF-1.7",
        {
            "response_headers": {
                "Content-Type": "application/pdf",
                "Content-Disposition": f'attachment; filename="{file_name}"',
                "Gotenberg-Version": "9.14.0",
            }
        },
    )


def _pdf(name: str = "statement.pdf") -> MultipartFile:
    return MultipartFile(b"%PDF-1.7", name)


def _application() -> FastAPI:
    app = FastAPI()

    @app.get("/invoice")
    async def invoice(
        gotenberg: Injected[GotenbergInterface], transport: Injected[MockHttpClient]
    ) -> PlainTextResponse:
        """Make one PDF from an HTML page."""
        transport.set_response_factory([_document("invoice.pdf")])
        made = await gotenberg.pdf().html().content_raw("<h1>Invoice</h1>").generate()
        _ = await made.process()
        return PlainTextResponse("made")

    @app.get("/secrets")
    async def secrets(
        gotenberg: Injected[GotenbergInterface], transport: Injected[MockHttpClient]
    ) -> PlainTextResponse:
        """Send passwords, a cookie, a webhook's header and URLs holding a password."""
        transport.set_response_factory(
            [
                _document("locked.pdf"),
                _document("signed.pdf"),
                _document("account.pdf"),
                _document("page.pdf"),
                MockResponse(b"", {"http_code": 204}),
            ]
        )
        pdf = gotenberg.pdf()
        for builder in (
            pdf.encrypt().files(_pdf()).user_password(_PLANTED_FOR_THE_USER),
            pdf.sign()
            .files(_pdf())
            .certificate(MultipartFile(b"certificate", "signer.p12"))
            .certificate_password(_PLANTED_FOR_THE_CERTIFICATE),
            pdf.html()
            .content_raw("<h1>Account</h1>")
            .cookies(Cookie("session", _PLANTED_IN_THE_COOKIE, "shop.test")),
            pdf.url().url(f"https://ann:{_PLANTED_IN_THE_PAGE_URL}@shop.test/page"),
        ):
            _ = await (await builder.generate()).process()
        _ = await (
            pdf.merge()
            .files(_pdf("a.pdf"), _pdf("b.pdf"))
            .webhook_url(
                "https://hooks.test/done",
                f"https://hook:{_PLANTED_IN_THE_WEBHOOK_URL}@hooks.test/events",
            )
            .webhook_extra_headers({"Authorization": _PLANTED_IN_THE_WEBHOOK_HEADER})
            .generate_async()
        )
        return PlainTextResponse("sent")

    setup(
        app,
        Kernel(
            APP,
            env="dev",
            debug=True,
            bundles={WebProfilerBundle: {"all": True}, GotenbergBundle: {"all": True}},
        ),
    )
    return app


@pytest.fixture(autouse=True)
def profiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FileProfilerStorage:
    """Where the application keeps its profiles: a folder of the test's own.

    Set before the application is built, which reads the folder from the environment.
    """
    monkeypatch.setenv("PROFILER_TEST_FOLDER", str(tmp_path))
    return FileProfilerStorage(tmp_path)


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Serve a fresh application inside its lifespan."""
    app = _application()
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://shop.test") as opened:
            yield opened


def _collected(profiles: FileProfilerStorage, token: str) -> Mapping[str, object]:
    stored = profiles.read(token)
    assert stored is not None
    return stored.get_collector("gotenberg")


async def test_the_profile_keeps_the_file_the_request_made(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    made = await client.get("/invoice")

    data = _collected(profiles, made.headers["x-debug-token"])

    calls = cast("list[Mapping[str, object]]", data["calls"])
    assert [(call["builder"], call["file_name"], call["status"]) for call in calls] == [
        ("HtmlPdfBuilder", "invoice.pdf", 200)
    ]


async def test_the_panel_lists_the_file_the_request_made(client: httpx.AsyncClient) -> None:
    made = await client.get("/invoice")

    panel = await client.get(
        f"/_profiler/{made.headers['x-debug-token']}", params={"panel": "gotenberg"}
    )

    assert panel.status_code == 200
    assert [
        shown
        for shown in ("HtmlPdfBuilder", "forms/chromium/convert/html", "invoice.pdf")
        if shown not in panel.text
    ] == []


async def test_the_toolbar_holds_the_gotenberg_item(client: httpx.AsyncClient) -> None:
    made = await client.get("/invoice")

    toolbar = await client.get(f"/_wdt/{made.headers['x-debug-token']}")

    assert 'data-xtr-panel="gotenberg"' in toolbar.text


async def test_the_calls_carrying_credentials_are_all_listed(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    sent = await client.get("/secrets")

    data = _collected(profiles, sent.headers["x-debug-token"])

    calls = cast("list[Mapping[str, object]]", data["calls"])
    assert [call["builder"] for call in calls] == [
        "EncryptPdfBuilder",
        "SignPdfBuilder",
        "HtmlPdfBuilder",
        "UrlPdfBuilder",
        "MergePdfBuilder",
    ]


async def test_no_credential_sent_is_kept_in_the_profile(
    client: httpx.AsyncClient, profiles: FileProfilerStorage
) -> None:
    sent = await client.get("/secrets")

    kept = json.dumps(_collected(profiles, sent.headers["x-debug-token"]))

    assert [planted for planted in _PLANTED if planted in kept] == []


async def test_no_credential_sent_is_shown_by_the_panel(client: httpx.AsyncClient) -> None:
    sent = await client.get("/secrets")

    panel = await client.get(
        f"/_profiler/{sent.headers['x-debug-token']}", params={"panel": "gotenberg"}
    )

    assert panel.status_code == 200
    assert [planted for planted in _PLANTED if planted in panel.text] == []


async def test_the_http_client_panel_shows_the_extra_headers_of_the_webhook_masked(
    client: httpx.AsyncClient,
) -> None:
    sent = await client.get("/secrets")

    panel = await client.get(
        f"/_profiler/{sent.headers['x-debug-token']}", params={"panel": "http_client"}
    )

    assert panel.status_code == 200
    assert "Gotenberg-Webhook-Extra-Http-Headers: ******" in panel.text
    assert _PLANTED_IN_THE_WEBHOOK_HEADER not in panel.text

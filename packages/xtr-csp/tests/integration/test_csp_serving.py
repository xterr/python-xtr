"""A served application sending its policy and security headers through the kernel's lifecycle.

Every application here is served through ``setup(app, kernel)``: the headers
are written by the bundle's listeners as each response starts, the nonce read
by a route through its unit of work is the one the header carries, and a
failure nothing answered still leaves with them.
"""

from __future__ import annotations

import re

import pytest
from fastapi import FastAPI
from jinja2 import DictLoader, Environment
from starlette.responses import HTMLResponse, RedirectResponse, Response, StreamingResponse
from xtr_dependency_injection import Injected, Kernel, current_unit_of_work
from xtr_http_kernel import setup
from xtr_jinja import TemplateRenderer

from tests.support.serving import serving
from xtr_csp import PolicyContext
from xtr_csp.bundle import CspBundle

pytestmark = pytest.mark.anyio

EVERY_HEADER = "tests.fixtures.app_csp"
HTML_ONLY = "tests.fixtures.app_csp_html"
CLOSED = "tests.fixtures.app_csp_none"
NONCE_IN_BODY = re.compile(r'nonce="(?P<nonce>[^"]+)"')
NONCE_IN_HEADER = re.compile(r"'nonce-(?P<nonce>[^']+)'")
IMMUTABLE = "public, max-age=31536000, immutable"


async def _nonce_from_the_unit() -> str:
    """Return the request's nonce, read from its unit of work while the template renders."""
    unit = current_unit_of_work()
    assert unit is not None
    return (await unit.get(PolicyContext)).nonce("script")


def _application(package: str) -> FastAPI:
    app = FastAPI()

    @app.get("/page")
    async def page(policy_context: Injected[PolicyContext]) -> HTMLResponse:
        return HTMLResponse(f'<script nonce="{policy_context.nonce("script")}">go()</script>')

    @app.get("/data")
    async def data() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/moved")
    async def moved() -> RedirectResponse:
        return RedirectResponse("/page", status_code=302)

    @app.get("/own")
    async def own() -> HTMLResponse:
        return HTMLResponse("<p>own</p>", headers={"Content-Security-Policy": "default-src 'none'"})

    @app.get("/boom")
    async def boom() -> HTMLResponse:
        raise RuntimeError("boom")

    @app.get("/streamed")
    async def streamed() -> StreamingResponse:
        environment = Environment(
            loader=DictLoader({"page.html": '<script nonce="{{ csp_nonce() }}">go()</script>'}),
            enable_async=True,
            autoescape=True,
        )
        body = TemplateRenderer(environment).stream(
            "page.html", {"csp_nonce": _nonce_from_the_unit}
        )
        return StreamingResponse(body, media_type="text/html")

    @app.get("/embed/player")
    async def player() -> HTMLResponse:
        return HTMLResponse("<p>player</p>")

    @app.get("/editor")
    async def editor() -> HTMLResponse:
        return HTMLResponse("<p>editor</p>")

    @app.get("/build/assets/main-A1.js")
    async def built_script() -> Response:
        return Response(
            "start()", media_type="application/javascript", headers={"Cache-Control": IMMUTABLE}
        )

    setup(
        app,
        Kernel(package, env="test", bundles={CspBundle: {"all": True}}, resources=(package,)),
    )
    return app


def _header_nonces(policy: str) -> set[str]:
    return {found.group("nonce") for found in NONCE_IN_HEADER.finditer(policy)}


async def test_an_html_page_carries_the_nonce_its_route_read() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/page")

    body_nonce = NONCE_IN_BODY.search(response.text)
    assert body_nonce is not None
    nonce = body_nonce.group("nonce")
    assert response.headers["content-security-policy"] == (
        f"default-src 'self'; object-src 'none'; script-src 'self' 'nonce-{nonce}'; "
        f"style-src 'self' 'nonce-{nonce}'"
    )


async def test_a_response_with_a_nonce_is_private() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/page")

    assert "private" in response.headers["cache-control"]


async def test_a_built_script_stays_cached_for_good_beside_a_page_given_the_nonce() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        script = await client.get("/build/assets/main-A1.js")
        page = await client.get("/editor")

    assert (
        script.headers["cache-control"],
        _header_nonces(script.headers["content-security-policy"]),
    ) == (
        IMMUTABLE,
        set(),
    )
    assert page.headers["cache-control"] == "private"
    assert len(_header_nonces(page.headers["content-security-policy"])) == 1


async def test_two_requests_carry_different_nonces() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        first = await client.get("/page")
        second = await client.get("/page")

    assert _header_nonces(first.headers["content-security-policy"]).isdisjoint(
        _header_nonces(second.headers["content-security-policy"])
    )


async def test_a_streamed_template_carries_the_nonce_the_header_sent_before_it_rendered() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/streamed")

    body_nonce = NONCE_IN_BODY.search(response.text)
    assert body_nonce is not None
    assert _header_nonces(response.headers["content-security-policy"]) == {
        body_nonce.group("nonce")
    }


async def test_a_json_response_gets_no_policy_when_only_html_does() -> None:
    async with serving(_application(HTML_ONLY)) as client:
        response = await client.get("/data")

    assert "content-security-policy" not in response.headers


async def test_an_html_page_gets_the_policy_when_only_html_does() -> None:
    async with serving(_application(HTML_ONLY)) as client:
        response = await client.get("/page")

    assert response.headers["content-security-policy"].startswith("default-src 'self'")


async def test_a_policy_closed_to_every_source_is_sent_as_written_and_stays_cacheable() -> None:
    async with serving(_application(CLOSED)) as client:
        response = await client.get("/editor")

    assert response.headers["content-security-policy"] == "default-src 'none'"
    assert "cache-control" not in response.headers


async def test_a_policy_closed_to_every_source_carries_no_nonce_the_page_asked_for() -> None:
    async with serving(_application(CLOSED)) as client:
        response = await client.get("/page")

    assert response.headers["content-security-policy"] == "default-src 'none'"


async def test_a_redirect_gets_no_policy() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/moved")

    assert response.status_code == 302
    assert "content-security-policy" not in response.headers


async def test_a_policy_the_route_set_is_kept() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/own")

    assert response.headers.get_list("content-security-policy") == ["default-src 'none'"]


async def test_an_unhandled_failure_carries_the_policy_and_nosniff() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/boom")

    assert response.status_code == 500
    assert response.headers["content-security-policy"].startswith("default-src 'self'")
    assert response.headers["x-content-type-options"] == "nosniff"


async def test_the_reporting_endpoints_are_sent_when_configured() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/page")

    assert response.headers["reporting-endpoints"] == 'csp="https://served.test/_csp/report"'


async def test_the_reporting_endpoints_are_not_sent_when_none_are_configured() -> None:
    async with serving(_application(HTML_ONLY)) as client:
        response = await client.get("/page")

    assert "reporting-endpoints" not in response.headers


async def test_every_other_configured_header_is_sent() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/page")

    assert {
        name: response.headers[name]
        for name in (
            "x-frame-options",
            "x-content-type-options",
            "referrer-policy",
            "permissions-policy",
        )
    } == {
        "x-frame-options": "DENY",
        "x-content-type-options": "nosniff",
        "referrer-policy": "no-referrer, strict-origin-when-cross-origin",
        "permissions-policy": "camera=(), microphone=(self)",
    }


async def test_a_page_under_an_allowed_path_may_be_framed() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/embed/player")

    assert "x-frame-options" not in response.headers


async def test_a_page_under_an_isolated_path_is_sent_its_cross_origin_policies() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/editor")

    assert (
        response.headers["cross-origin-embedder-policy"],
        response.headers["cross-origin-opener-policy"],
    ) == ("require-corp", "same-origin")


async def test_a_page_under_no_isolated_path_is_sent_no_cross_origin_policy() -> None:
    async with serving(_application(EVERY_HEADER)) as client:
        response = await client.get("/page")

    assert "cross-origin-opener-policy" not in response.headers

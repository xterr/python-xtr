"""The served FastAPI application the asset and csp bridge tests drive.

Each route renders a template through the renderer the kernel holds, as a whole or streamed: what
the template asks of the request's policy is read from the request being served, and the header
the policy listener writes as the response starts carries it.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup

from tests.fixtures.bridge_asset_csp_app.bundles import BUNDLES
from xtr_jinja import (
    TemplateRendererInterface,  # noqa: TC001 — FastAPI reads the routes' annotations at runtime
)

__all__ = ["app", "kernel"]

app = FastAPI()


@app.get("/page", response_class=HTMLResponse)
async def page(renderer: Injected[TemplateRendererInterface]) -> str:
    """Load the build's entry: its stylesheets, its module and its preloads."""
    return await renderer.render("page.html.j2")


@app.get("/inline", response_class=HTMLResponse)
async def inline(renderer: Injected[TemplateRendererInterface]) -> str:
    """Write inline code, allowed by its hash or by the nonce."""
    return await renderer.render("inline.html.j2")


@app.get("/streamed")
async def streamed(renderer: Injected[TemplateRendererInterface]) -> StreamingResponse:
    """Write the same inline code, rendered only once the headers left."""
    return StreamingResponse(renderer.stream("inline.html.j2"), media_type="text/html")


kernel = Kernel("tests.fixtures.bridge_asset_csp_app", env="test", bundles=BUNDLES)
setup(app, kernel)

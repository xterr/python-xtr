"""The served FastAPI application the security bridge tests drive.

Each route renders a template through the renderer the kernel holds: what the template says
of the user, of a role and of a forgery token is read from the request being served.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from xtr_dependency_injection import Injected, Kernel
from xtr_http_kernel import setup

from tests.fixtures.bridge_security_app.bundles import BUNDLES
from xtr_jinja import (
    TemplateRendererInterface,  # noqa: TC001 — FastAPI reads the routes' annotations at runtime
)

__all__ = ["app", "kernel"]

app = FastAPI()


@app.get("/api/page", response_class=HTMLResponse)
async def page(renderer: Injected[TemplateRendererInterface]) -> str:
    """Say who is authenticated, and whether as an administrator."""
    return await renderer.render("page.html.j2")


@app.get("/login", response_class=HTMLResponse)
async def login(renderer: Injected[TemplateRendererInterface]) -> str:
    """Render the login form, with the forgery token it carries."""
    return await renderer.render("login.html.j2")


kernel = Kernel("tests.fixtures.bridge_security_app", env="test", bundles=BUNDLES)
setup(app, kernel)

"""Every panel the libraries ship, rendered for a request a served application really made."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from fastapi import FastAPI
from starlette.responses import HTMLResponse
from xtr_cache.bundle import CacheBundle
from xtr_dependency_injection import Kernel
from xtr_http_client.bundle import HttpClientBundle
from xtr_http_kernel import setup
from xtr_mailer.bundle import MailerBundle
from xtr_messenger.bundle import MessengerBundle
from xtr_notifier.bundle import NotifierBundle
from xtr_orm.bundle import OrmBundle
from xtr_security.bundle import SecurityBundle
from xtr_serializer.bundle import SerializerBundle
from xtr_translation.bundle import TranslationBundle
from xtr_workflow.bundle import WorkflowBundle

from tests.support.serving import PAGE, serving
from xtr_web_profiler.bundle import WebProfilerBundle

if TYPE_CHECKING:
    import httpx

pytestmark = pytest.mark.anyio

_PANELS: Final = (
    "cache",
    "http_client",
    "jinja",
    "mailer",
    "messenger",
    "notifier",
    "orm",
    "security",
    "serializer",
    "translation",
    "workflow",
)


def _application() -> FastAPI:
    """Build the shop with the web profiler and every library shipping a panel listed."""
    kernel = Kernel(
        "tests.fixtures.shop",
        env="dev",
        debug=True,
        bundles={
            WebProfilerBundle: {"all": True},
            CacheBundle: {"all": True},
            HttpClientBundle: {"all": True},
            MailerBundle: {"all": True},
            MessengerBundle: {"all": True},
            NotifierBundle: {"all": True},
            OrmBundle: {"all": True},
            SecurityBundle: {"all": True},
            SerializerBundle: {"all": True},
            TranslationBundle: {"all": True},
            WorkflowBundle: {"all": True},
        },
        resources=("tests.fixtures.shop",),
    )
    app = FastAPI()

    @app.get("/page")
    async def page() -> HTMLResponse:
        return HTMLResponse(PAGE)

    setup(app, kernel)
    return app


async def _profiled_page(client: httpx.AsyncClient) -> str:
    """Serve the page, and return the token of its profile."""
    page = await client.get("/page")
    return page.headers["x-debug-token"]


@pytest.mark.parametrize("panel", _PANELS)
async def test_the_panel_of_every_library_renders_on_the_profile_page(panel: str) -> None:
    async with serving(_application()) as client:
        token = await _profiled_page(client)
        response = await client.get(f"/_profiler/{token}", params={"panel": panel})

    assert response.status_code == 200
    selected = f'href="http://shop.test/_profiler/{token}?panel={panel}" aria-current="page"'
    assert selected in response.text


async def test_the_toolbar_holds_an_item_for_the_panel_of_every_library() -> None:
    async with serving(_application()) as client:
        token = await _profiled_page(client)
        toolbar = await client.get(f"/_wdt/{token}")

    assert toolbar.status_code == 200
    drawn = [panel for panel in _PANELS if f'data-xtr-panel="{panel}"' in toolbar.text]
    assert drawn == list(_PANELS)

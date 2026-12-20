"""The API's interactive documentation, ``/docs``, under a content security policy of its own.

FastAPI's Swagger UI page loads its script and stylesheet from a CDN, and starts them with an
inline script. Rather than widening the shop's policy for one page, this route sends a policy
of its own — the CDN allowed for scripts and styles, the inline script allowed by its hash,
taken of the page as rendered — and the policy listener leaves a header the response already
carries in place. Every other page keeps the policy of ``config/packages/csp.py``; this one
still gets its report-only policy and the other security headers.

The page's icon is the shop's own, asked of the ``static`` asset package in code, the way a
template asks ``asset()``.
"""

from __future__ import annotations

from html.parser import HTMLParser
from typing import Final, override

from fastapi import APIRouter
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from xtr_asset import Packages
from xtr_csp import Policy, PolicyContext
from xtr_dependency_injection import Injected

from bookshop.config.packages.csp import REPORT_PATH

__all__ = ["router"]

#: Where FastAPI's Swagger UI page loads Swagger UI from.
_SWAGGER_UI_CDN: Final = "https://cdn.jsdelivr.net"

_POLICY: Final = Policy.from_mapping(
    {
        "default-src": ["self"],
        "script-src": ["self", _SWAGGER_UI_CDN],
        "style-src": ["self", _SWAGGER_UI_CDN],
        "img-src": ["self", "data:"],
        "object-src": ["none"],
        "base-uri": ["self"],
        "frame-ancestors": ["none"],
        "form-action": ["self"],
        "report-uri": [REPORT_PATH],
        "report-to": "csp",
    }
)

router = APIRouter()


class _InlineScripts(HTMLParser):
    """Collects the text of every ``<script>`` element without a ``src``, as the browser reads it.

    An HTML parser rather than a pattern: it finds the element whatever the case of its tag
    and whatever its attributes, the way the browser that enforces the hash does.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.scripts: list[str] = []
        self._current: list[str] | None = None

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script" and not any(name == "src" for name, _ in attrs):
            self._current = []

    @override
    def handle_data(self, data: str) -> None:
        if self._current is not None:
            self._current.append(data)

    @override
    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._current is not None:
            self.scripts.append("".join(self._current))
            self._current = None


@router.get("/docs", include_in_schema=False)
async def api_docs(
    policy_context: Injected[PolicyContext],
    packages: Injected[Packages],
) -> HTMLResponse:
    """Render Swagger UI, and the policy that lets it run and nothing more."""
    page = get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="bookshop — Swagger UI",
        swagger_favicon_url=await packages.url("favicon.svg", "static"),
        # No badge from the public validator: the page talks to this application alone.
        swagger_ui_parameters={"validatorUrl": None},
    )
    inline = _InlineScripts()
    inline.feed(bytes(page.body).decode())
    inline.close()
    for script in inline.scripts:
        # Hashed as the element's text, which is what the browser hashes.
        policy_context.add_script(f"<script>{script}</script>")
    page.headers["Content-Security-Policy"] = _POLICY.directives.build_header_value(
        policy_context.signatures()
    )
    return page

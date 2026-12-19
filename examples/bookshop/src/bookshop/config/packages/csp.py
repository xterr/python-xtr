"""The content security policy, and the other security headers, every response is sent.

**Enforced**, strict: scripts, styles, images and fetches from the shop itself and from
nowhere else — the passkey ceremonies are the browser's own API, called by the build's
scripts (``frontend/src/webauthn.ts``), so no library is loaded from another origin; no
plugins, no ``<base>`` elsewhere, no framing, forms posted to the shop alone. Inline code
runs only with the request's nonce — every tag ``entry_script_tags()`` and
``entry_link_tags()`` write carries it, and so does the login page's preload of the sign-in
chunk — or by its hash: the layout's two inline elements, inside ``{% csp_script %}`` and
``{% csp_style %}``.
``/docs`` sends a policy of its own, which this one leaves in place (``web/api_docs.py``).

**Report-only**, the next step tried before it is enforced: Trusted Types, so the browser
reports every script sink still handed a plain string. Each breach of either policy is posted
to ``/_csp/report`` — named both ways, ``report-uri`` for the browsers that only know it,
``report-to`` with ``Reporting-Endpoints`` for the others — which ``config/routes/csp.py``
serves, and is logged on the ``csp`` channel.

The other headers: ``nosniff`` everywhere, no framing (``X-Frame-Options: DENY`` for the
browsers ignoring ``frame-ancestors``), the referrer cut to the origin across sites, the
browser features the shop never uses turned off, and the sign-in and account pages kept in
a browsing context group of their own (``Cross-Origin-Opener-Policy: same-origin``), so no
page of another site that opened them, or that they open, holds a reference to them.

In ``dev`` alone the policy also lets the page load from the Vite dev server, which
``config/packages/asset.py`` names: its scripts, the images its stylesheets name, and its
websocket. A policy only this application knows the pages of is written here, not by its
recipe; ``bookshop debug:config csp`` shows how it resolved.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from xtr_csp.bundle import (
    ClickjackingConfig,
    CrossOriginIsolationConfig,
    CrossOriginPathConfig,
    CspConfig,
)
from xtr_dependency_injection import configure, when

__all__ = ["REPORT_PATH", "csp", "csp_in_dev"]

#: Where browsers post what breached a policy: the endpoint ``config/routes/csp.py`` serves.
REPORT_PATH: Final = "/_csp/report"

#: The Vite dev server ``config/packages/asset.py`` names, and its websocket.
_DEV_SERVER: Final = "http://localhost:5173"
_DEV_SERVER_SOCKET: Final = "ws://localhost:5173"


@configure
def csp() -> CspConfig:
    """Enforce the strict policy, try Trusted Types, and send the other security headers."""
    return CspConfig(
        enforce={
            "default-src": ("self",),
            # Written out though default-src says the same: a page's nonce and hashes join it.
            "script-src": ("self",),
            "style-src": ("self",),
            "img-src": ("self", "data:"),
            "object-src": ("none",),
            "base-uri": ("self",),
            "frame-ancestors": ("none",),
            "form-action": ("self",),
            "report-uri": (REPORT_PATH,),
            "report-to": "csp",
        },
        report={
            # A keyword the policy model does not know is written quoted already.
            "require-trusted-types-for": ("'script'",),
            "report-uri": (REPORT_PATH,),
            "report-to": "csp",
        },
        reporting_endpoints={"csp": REPORT_PATH},
        clickjacking=ClickjackingConfig(paths={"^/": "DENY"}),
        content_type_nosniff=True,
        # The preferred policy last: a browser uses the last one it knows.
        referrer_policy=("no-referrer", "strict-origin-when-cross-origin"),
        permissions_policy={
            "camera": (),
            "microphone": (),
            "geolocation": (),
            "payment": (),
            "publickey-credentials-create": ("self",),
            "publickey-credentials-get": ("self",),
        },
        cross_origin_isolation=CrossOriginIsolationConfig(
            paths={
                "^/(login|2fa|account)": CrossOriginPathConfig(coop="same-origin"),
                "^/(build|static)/": CrossOriginPathConfig(corp="same-origin"),
            },
        ),
    )


@configure
@when("dev")
def csp_in_dev(config: CspConfig) -> CspConfig:
    """Let the page load its entries from the Vite dev server, and talk to it, while developing."""
    enforce = dict(config.enforce)
    enforce["script-src"] = ("self", _DEV_SERVER)
    enforce["img-src"] = ("self", "data:", _DEV_SERVER)
    enforce["connect-src"] = ("self", _DEV_SERVER, _DEV_SERVER_SOCKET)
    return replace(config, enforce=enforce)

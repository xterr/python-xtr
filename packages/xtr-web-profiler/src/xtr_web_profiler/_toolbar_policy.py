"""The toolbar's nonce under the content security policy of the page it is drawn into.

The toolbar is an inline script and an inline style, which a page's policy
blocks unless it names their nonce. The nonce is the page's own when its
policy was sent with one — xtr-csp keeps it on the request's state — so the
page's inline code and the toolbar run on one; the policy is merged with
xtr-csp's :meth:`~xtr_csp.Policy.merge_into`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_csp import NonceGenerator, Policy
from xtr_csp.event_listener import NONCE_STATE_KEY

if TYPE_CHECKING:
    from collections.abc import Mapping

    from starlette.datastructures import Headers, MutableHeaders

__all__ = ["disable_csp", "let_nonces_through", "toolbar_nonces"]

_POLICY_HEADERS: Final = (
    "content-security-policy",
    "content-security-policy-report-only",
    "x-content-security-policy",
)
# A toolbar fragment the page fetches later sends the page's nonces back in these.
_SCRIPT_NONCE_HEADER: Final = "x-profiler-script-nonce"
_STYLE_NONCE_HEADER: Final = "x-profiler-style-nonce"


def toolbar_nonces(request_headers: Headers, state: Mapping[str, object]) -> dict[str, str]:
    """Return the toolbar's script and style nonces, under the names its templates read.

    A toolbar fragment fetched later sends back the page's own. Otherwise both
    are the nonce the page's policy was sent with, or one fresh nonce.
    """
    page_nonce = state.get(NONCE_STATE_KEY)
    nonce = page_nonce if isinstance(page_nonce, str) else NonceGenerator().generate()
    return {
        "csp_script_nonce": request_headers.get(_SCRIPT_NONCE_HEADER) or nonce,
        "csp_style_nonce": request_headers.get(_STYLE_NONCE_HEADER) or nonce,
    }


def let_nonces_through(headers: MutableHeaders, nonces: Mapping[str, str]) -> None:
    """Let the toolbar's ``nonces`` through every policy ``headers`` carries.

    Each script and style directive gets the nonce beside ``'unsafe-inline'``,
    which only a browser that knows no nonce reads. A response with no policy
    is left alone.
    """
    signatures = {
        "script-src": [f"'nonce-{nonces['csp_script_nonce']}'"],
        "style-src": [f"'nonce-{nonces['csp_style_nonce']}'"],
    }
    for name in _POLICY_HEADERS:
        policy = headers.get(name)
        if policy is not None:
            headers[name] = Policy.merge_into(policy, signatures, add_unsafe_inline=True)


def disable_csp(headers: MutableHeaders) -> None:
    """Remove every policy ``headers`` carries: the profiler's own pages run under none."""
    for name in _POLICY_HEADERS:
        if name in headers:
            del headers[name]

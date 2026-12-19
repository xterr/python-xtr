"""The content security policy, and the other security headers, every response is sent.

Every response is sent ``X-Content-Type-Options: nosniff``, so a browser never
runs a file as a type it guessed. No policy is sent until one is written here:
a policy only this application knows the pages of could break every one of
them. The lines below are a strict start — the application's own scripts,
styles, images and fonts, no plugins, no ``<base>`` elsewhere, no framing — that
lets inline code run only through the request's nonce. Try it under
``report=`` first: the browser reports what it would block, and blocks nothing.
"""

from __future__ import annotations

from xtr_csp.bundle import CspConfig
from xtr_dependency_injection import configure

__all__ = ["csp"]


@configure
def csp() -> CspConfig:
    """Forbid guessing media types; send no policy yet."""
    return CspConfig(
        # enforce={
        #     "default-src": ("self",),
        #     "object-src": ("none",),
        #     "base-uri": ("self",),
        #     "frame-ancestors": ("none",),
        # },
        content_type_nosniff=True,
    )

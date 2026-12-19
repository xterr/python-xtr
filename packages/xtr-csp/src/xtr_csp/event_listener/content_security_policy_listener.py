"""Writing the content security policy, with the request's nonce and hashes, as a response starts.

A dispatcher keeps its listeners for the application's life, and a listener it
keeps cannot hold what belongs to one request — the nonce and hashes the page
asked for. This listener is a function instead: the container fills its
injected parameters on every call, from the unit of work the request opened,
so the policy context it reads is the request's own.
"""

from __future__ import annotations

from typing import Final

# The dispatcher reads the listener's signature at runtime to find its event
# and to fill the policy headers and the request's context from the container,
# so all three stay importable here.
from xtr_dependency_injection import (
    Injected,  # noqa: TC002 -- the dispatcher and the container read this annotation at runtime
)
from xtr_event_dispatcher import as_event_listener
from xtr_http_kernel import ResponseEvent

from xtr_csp.policy_context import (
    PolicyContext,  # noqa: TC001 -- the dispatcher and the container read this annotation at runtime
)
from xtr_csp.policy_headers import (
    PolicyHeaders,  # noqa: TC001 -- the dispatcher and the container read this annotation at runtime
)

__all__ = ["NONCE_STATE_KEY", "PRIORITY", "write_content_security_policy"]

#: The key the request's nonce is kept under on its state bag, once the policy
#: carrying it is written: what writes markup after the headers — a debug
#: toolbar injected into the page — reads it there.
NONCE_STATE_KEY: Final = "csp_nonce"

#: The priority the policy is written at: after the listeners at the
#: dispatcher's default, which may still render inline code into the page.
PRIORITY: Final = -64

_CONTENT_TYPE: Final = "content-type"
_CACHE_CONTROL: Final = "cache-control"
_PUBLIC: Final = "public"
_PRIVATE: Final = "private"
_KEPT_FROM_SHARED_CACHES: Final = frozenset({_PRIVATE, "no-store"})

# The media types of a document a browser renders, whose markup may hold inline code a
# nonce lets run — and so may still ask for one once its headers are gone.
_DOCUMENTS: Final = frozenset({"text/html", "application/xhtml+xml"})


@as_event_listener(ResponseEvent, priority=PRIORITY)
def write_content_security_policy(
    event: ResponseEvent,
    policy_headers: Injected[PolicyHeaders],
    policy_context: Injected[PolicyContext],
) -> None:
    """Write the policy the response carries, with what its page asked to allow, then seal it.

    When the response is an HTML document — ``text/html`` or
    ``application/xhtml+xml`` — and either policy restricts inline code, the
    nonce is minted now, even if the page has not asked for it yet: a streamed
    body renders after the headers leave, and the nonce it asks for then must
    be the one they carry. Any other response — a built script or stylesheet,
    JSON, an image — holds no markup to run inline code from, so it is sent
    the policy with only what its handling asked for, and keeps its caching: a
    file meant to be cached by every shared cache stays so.

    A response carrying a nonce — minted here, or asked for by whatever
    handled the request — is made private, so no shared cache hands one
    visitor's nonce to another, and the nonce is kept on the request's state
    under :data:`NONCE_STATE_KEY`.

    The context is sealed whatever the response, so a hash asked for once the
    headers are gone fails loudly rather than being left out of the policy.
    """
    try:
        if not policy_headers.applies(event.request, event.headers, event.status_code):
            return
        if _is_document(event) and policy_headers.needs_nonce():
            _ = policy_context.nonce("script")
            _ = policy_context.nonce("style")
        policy_headers.write(event.headers, policy_context.signatures())
        if policy_context.nonce_issued():
            event.state[NONCE_STATE_KEY] = policy_context.nonce("script")
            _make_private(event)
    finally:
        policy_context.seal()


def _is_document(event: ResponseEvent) -> bool:
    """Tell whether the response is an HTML document, by its media type without parameters."""
    media_type = event.headers.get(_CONTENT_TYPE, "").split(";", 1)[0]
    return media_type.strip().lower() in _DOCUMENTS


def _make_private(event: ResponseEvent) -> None:
    """Keep the response out of shared caches, leaving its other caching directives as they are."""
    directives = [
        directive.strip()
        for directive in event.headers.get(_CACHE_CONTROL, "").split(",")
        if directive.strip()
    ]
    if any(directive.lower() in _KEPT_FROM_SHARED_CACHES for directive in directives):
        return
    kept = [directive for directive in directives if directive.lower() != _PUBLIC]
    event.headers[_CACHE_CONTROL] = ", ".join((*kept, _PRIVATE))

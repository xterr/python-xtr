"""The request surface an incoming HTTP request is matched and measured against.

A matcher answers one question about a request that arrived — its method, path, host, port,
scheme, a header, a query parameter, an attribute, the address it came from, whether its body
is JSON, or whatever a callable reads of it — and a chain of them answers the whole of it, so
what a piece of code claims is a value it can be handed rather than a condition written into
it.

Beside them are the address helpers those questions are built on: whether an IP falls inside a
network, and whether it is one only this network can reach.

A request is also measured: a request rate limiter counts it under the limits its own content
names — the account it carries, the address it came from — and answers with the strictest of
them, without this library prescribing where the count is kept. And a response is helped
along too, with the header value that sets a cookie on the client, or clears one.

A request can also be stateful: a session carries attributes under an ID cookie, kept in
whatever storage the application points at.

And a request says what it would rather be answered with: an accept header is read into
the items it lists, the most wanted first, and the languages a request asks for are
matched against the locales an application can answer in.
"""

from __future__ import annotations

from .accept_header import AcceptHeader
from .accept_header_item import AcceptHeaderItem
from .chain_request_matcher import ChainRequestMatcher
from .client_address import client_address
from .ip_utils import IpUtils
from .preferred_language import languages, preferred_language
from .rate_limiter import (
    AbstractRequestRateLimiter,
    PeekableRequestRateLimiterInterface,
    RateLimiterInterface,
    RequestRateLimiterInterface,
    RequestRateLimitInterface,
)
from .request_matcher import (
    AttributesRequestMatcher,
    CallableRequestMatcher,
    HeaderRequestMatcher,
    HostRequestMatcher,
    IpsRequestMatcher,
    IsJsonRequestMatcher,
    MethodRequestMatcher,
    PathRequestMatcher,
    PortRequestMatcher,
    QueryParameterRequestMatcher,
    SchemeRequestMatcher,
)
from .request_matcher_interface import RequestMatcherInterface
from .response_cookie import cleared_cookie_header_value, cookie_header_value
from .session import Session, SessionCookieConfig, SessionInterface
from .session.storage import MemorySessionStorage, SessionStorageInterface

__all__ = [
    "AbstractRequestRateLimiter",
    "AcceptHeader",
    "AcceptHeaderItem",
    "AttributesRequestMatcher",
    "CallableRequestMatcher",
    "ChainRequestMatcher",
    "HeaderRequestMatcher",
    "HostRequestMatcher",
    "IpUtils",
    "IpsRequestMatcher",
    "IsJsonRequestMatcher",
    "MemorySessionStorage",
    "MethodRequestMatcher",
    "PathRequestMatcher",
    "PeekableRequestRateLimiterInterface",
    "PortRequestMatcher",
    "QueryParameterRequestMatcher",
    "RateLimiterInterface",
    "RequestMatcherInterface",
    "RequestRateLimitInterface",
    "RequestRateLimiterInterface",
    "SchemeRequestMatcher",
    "Session",
    "SessionCookieConfig",
    "SessionInterface",
    "SessionStorageInterface",
    "cleared_cookie_header_value",
    "client_address",
    "cookie_header_value",
    "languages",
    "preferred_language",
]

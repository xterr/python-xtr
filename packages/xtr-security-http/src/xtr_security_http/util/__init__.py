"""The small helpers the security family's routes and stateful half share.

The target path keeps a login's return trip; the JSON answers, the forgery
check and the state bag serve a route of a package built on the family — or of
the application — the way the family's own routes are served. The base64url
writer and its strict reader carry the family's binary values, and the client
key counts a request's client, the way the family's own routes carry and count
them. The same-origin rule weighs a redirect target before an answer names it,
and the redirect-target rule checks the shape of one a configuration names.
"""

from __future__ import annotations

from .base64url import BASE64URL, base64url, decoded_base64url
from .client_address import client_key
from .json_answers import (
    UNCACHED,
    json_answer,
    json_response,
    media_type_of,
    uncached,
    wants_json,
    written_as_json,
)
from .request_forgery import DEFAULT_CSRF_HEADER, is_unforged
from .same_origin import is_redirect_target, is_same_origin
from .state_bag import with_state_bag
from .target_path import get_target_path, remove_target_path, save_target_path

__all__ = [
    "BASE64URL",
    "DEFAULT_CSRF_HEADER",
    "UNCACHED",
    "base64url",
    "client_key",
    "decoded_base64url",
    "get_target_path",
    "is_redirect_target",
    "is_same_origin",
    "is_unforged",
    "json_answer",
    "json_response",
    "media_type_of",
    "remove_target_path",
    "save_target_path",
    "uncached",
    "wants_json",
    "with_state_bag",
    "written_as_json",
]

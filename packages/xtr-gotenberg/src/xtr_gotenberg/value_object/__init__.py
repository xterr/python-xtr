"""The structured values a request carries, and what the server says about itself.

Each value sent inside a JSON form field — a cookie, a download, a bookmark — checks at
construction what Gotenberg would refuse, and turns into that field's JSON with ``to_json()``,
under the keys Gotenberg reads. The Gotenberg version and the server's health are read from
what it answers.
"""

from __future__ import annotations

from .bookmark import Bookmark
from .cookie import Cookie
from .download_from import DownloadFrom
from .encryption_permissions import EncryptionPermissions
from .file_bookmarks import FileBookmarks
from .health_status import HealthStatus
from .json_value import JsonValue
from .placement import Placement
from .redaction_region import RedactionRegion
from .version import Version

__all__ = [
    "Bookmark",
    "Cookie",
    "DownloadFrom",
    "EncryptionPermissions",
    "FileBookmarks",
    "HealthStatus",
    "JsonValue",
    "Placement",
    "RedactionRegion",
    "Version",
]

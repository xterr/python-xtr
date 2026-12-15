"""The content type a file is sent as when nobody gave it one."""

from __future__ import annotations

import mimetypes
from typing import Final

__all__ = ["guessed_type"]

_OCTET_STREAM: Final = "application/octet-stream"


def guessed_type(file_name: str) -> str:
    """Return the content type a file called ``file_name`` is taken to be.

    The rule a :class:`~xtr_http_client_contracts.MultipartFile` given no content type is
    sent under: what its name suggests, and bytes when the name suggests nothing — so what
    is recorded is what the wire would have carried.
    """
    return mimetypes.guess_type(file_name)[0] or _OCTET_STREAM

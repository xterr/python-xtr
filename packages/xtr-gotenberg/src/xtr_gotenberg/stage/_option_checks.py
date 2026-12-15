"""The checks several stages make of an option of the same kind."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final
from urllib.parse import urlsplit

from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

if TYPE_CHECKING:
    from xtr_gotenberg.enumeration import StageOperation

__all__ = ["check_http_url", "check_opacity", "check_pages", "is_http_url"]

_HTTP_SCHEMES: Final = frozenset({"http", "https"})


def check_opacity(operation: StageOperation, opacity: float | None) -> None:
    """Refuse an opacity outside 0, opaque, to 1, which Gotenberg answers with a 400.

    Raises:
        InvalidBuilderConfigurationError: When ``opacity`` is given and outside 0 to 1.
    """
    if opacity is not None and not 0 <= opacity <= 1:
        raise InvalidBuilderConfigurationError(
            f"The {operation} stage takes an opacity from 0 to 1, got {opacity:g}"
        )


def check_http_url(operation: StageOperation, option: str, url: str | None) -> None:
    """Refuse anything but an absolute ``http`` or ``https`` URL, which Gotenberg cannot reach.

    Raises:
        InvalidBuilderConfigurationError: When ``url`` is given and is not such a URL.
    """
    if url is not None and not is_http_url(url):
        raise InvalidBuilderConfigurationError(
            f"The {operation} stage's {option} must be an http:// or https:// URL, got {url!r}"
        )


def check_pages(operation: StageOperation, pages: str) -> None:
    """Refuse blank ``pages`` where a stage cannot do without them.

    Raises:
        MissingRequiredFieldError: When ``pages`` holds nothing but blanks.
    """
    if not pages.strip():
        raise MissingRequiredFieldError(
            f"The {operation} stage needs the pages it works on, such as '1-3,5', 'odd' or 'last'"
        )


def is_http_url(url: str) -> bool:
    """Tell whether ``url`` is an absolute ``http`` or ``https`` URL naming a host."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    # The host is what follows the credentials; a URL naming none has nowhere to go.
    return parts.scheme in _HTTP_SCHEMES and bool(parts.netloc.rpartition("@")[2])

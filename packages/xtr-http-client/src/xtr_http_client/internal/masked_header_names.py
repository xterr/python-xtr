"""The headers a request asks to be kept masked by whatever traces it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from xtr_http_client_contracts import RequestOptions

__all__ = ["masked_header_names"]

_HINT: Final = "trace_masked_headers"


def masked_header_names(options: RequestOptions) -> frozenset[str]:
    """Return the headers ``extra.trace_masked_headers`` names, in lower case.

    A header is a credential by its name for every request — ``Authorization``, ``Cookie`` —
    or only for the service it is sent to, which alone knows that a header of its own carries
    one. Such a request names the header in ``extra.trace_masked_headers``, one name or a
    collection of them, and a tracing client and the profiler's panel keep its value masked.
    An entry there that names no header is another client's to read, and masks nothing.

    Args:
        options: The options the request was made with.

    Returns:
        The names, compared without regard to case as header names are.
    """
    extra = options.get("extra")
    named = None if extra is None else extra.get(_HINT)
    match named:
        case str():
            return frozenset({named.lower()})
        case list() | tuple() | set() | frozenset():
            entries = cast("list[object] | tuple[object, ...] | frozenset[object]", named)
            return frozenset(entry.lower() for entry in entries if isinstance(entry, str))
        case _:
            return frozenset()

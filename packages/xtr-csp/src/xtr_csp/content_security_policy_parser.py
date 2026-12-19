"""Turns the sources a policy is configured with into the tokens its header carries."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["ContentSecurityPolicyParser"]

_KEYWORDS: Final = frozenset(
    {
        "self",
        "unsafe-inline",
        "unsafe-eval",
        "wasm-unsafe-eval",
        "strict-dynamic",
        "unsafe-hashes",
        "report-sample",
        "unsafe-allow-redirects",
        "none",
        "inline-speculation-rules",
    }
)
_SIGNATURE_PREFIXES: Final = ("nonce-", "sha256-", "sha384-", "sha512-")


@final
class ContentSecurityPolicyParser:
    """Quotes the keywords, nonces and hashes in a configured source list.

    In a header, ``'self'`` is a keyword and ``self`` is a host named "self";
    a nonce or a hash without its quotes is a host too. Every one of them
    therefore has to be written quoted, which is easy to forget in
    configuration — so configuration writes them bare and this quotes them.
    A token already quoted is left as it is, and anything else — a host, a
    scheme, ``*`` — is never quoted.
    """

    __slots__ = ()

    def parse_source_list(self, source_list: Sequence[str]) -> tuple[str, ...]:
        """Return ``source_list`` with its keywords, nonces and hashes quoted, in order."""
        return tuple(
            f"'{source}'"
            if source in _KEYWORDS or source.startswith(_SIGNATURE_PREFIXES)
            else source
            for source in source_list
        )

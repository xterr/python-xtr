"""How nonces and hashes join a script or style directive.

Building a policy's header and merging into a header already written follow
the same rule, so an inline script is allowed the same way whichever path its
page took.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["authorizes_inline", "sign"]

_UNSAFE_INLINE: Final = "'unsafe-inline'"
_NONE: Final = "'none'"
_SIGNATURE_PREFIXES: Final = ("'nonce-", "'sha256-", "'sha384-", "'sha512-")


def authorizes_inline(sources: Sequence[str]) -> bool:
    """Tell whether a directive already runs any inline code: inline allowed, no nonce or hash.

    A browser ignores ``'unsafe-inline'`` beside a nonce or a hash, so signing
    such a directive would block every inline script it runs today; it is left
    as it is instead, and the signed code runs anyway.
    """
    if _UNSAFE_INLINE not in sources:
        return False
    return not any(source.startswith(_SIGNATURE_PREFIXES) for source in sources)


def sign(
    sources: Sequence[str], signatures: Sequence[str], add_unsafe_inline: bool
) -> tuple[str, ...]:
    """Return the sources without ``'none'``, then ``'unsafe-inline'`` if asked, then signatures.

    ``'none'`` beside any other source is ignored by the browser, which warns
    about it; dropping it says the same thing cleanly.
    """
    return (
        *(source for source in sources if source != _NONE),
        *((_UNSAFE_INLINE,) if add_unsafe_inline else ()),
        *signatures,
    )

"""The directives of one content security policy, and the header value they make."""

from __future__ import annotations

import difflib
import re
from enum import Enum, auto
from typing import TYPE_CHECKING, Final, assert_never, final

from ._signing import authorizes_inline, is_closed, sign
from .exception import InvalidDirectiveError

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["DirectiveSet"]


class _Kind(Enum):
    """What a directive's value is."""

    LIST = auto()
    """At least one source, URI or token."""

    OPTIONAL_LIST = auto()
    """Tokens, possibly none: written bare, the directive is at its strictest."""

    REPORTING_GROUP = auto()
    """The name of one reporting group."""

    NO_VALUE = auto()
    """Written bare when on, left out when off."""


_KINDS: Final[Mapping[str, _Kind]] = {
    # Fetch directives: a browser falls back to default-src for one left out.
    "default-src": _Kind.LIST,
    "script-src": _Kind.LIST,
    "script-src-elem": _Kind.LIST,
    "script-src-attr": _Kind.LIST,
    "style-src": _Kind.LIST,
    "style-src-elem": _Kind.LIST,
    "style-src-attr": _Kind.LIST,
    "img-src": _Kind.LIST,
    "font-src": _Kind.LIST,
    "connect-src": _Kind.LIST,
    "media-src": _Kind.LIST,
    "object-src": _Kind.LIST,
    "frame-src": _Kind.LIST,
    "child-src": _Kind.LIST,
    "worker-src": _Kind.LIST,
    "manifest-src": _Kind.LIST,
    # Source lists nothing falls back to: left out, they allow everything.
    "base-uri": _Kind.LIST,
    "form-action": _Kind.LIST,
    "frame-ancestors": _Kind.LIST,
    # Sandboxing, reporting, upgrading and trusted types: none of them is a source list.
    "sandbox": _Kind.OPTIONAL_LIST,
    "report-uri": _Kind.LIST,
    "report-to": _Kind.REPORTING_GROUP,
    "upgrade-insecure-requests": _Kind.NO_VALUE,
    "block-all-mixed-content": _Kind.NO_VALUE,
    "require-trusted-types-for": _Kind.LIST,
    "trusted-types": _Kind.OPTIONAL_LIST,
}

_DEFAULT_SRC: Final = "default-src"

# One value of a directive: visible ASCII, but neither ";", which ends a directive, nor ",",
# which ends a policy. Whitespace would part it into two values, and a control character —
# a line break above all — is one no header may carry.
_VALUE: Final = re.compile(r"[!-+\--:<-~]+")
_NONE: Final = "'none'"

# The fetch directives a browser falls back from straight to default-src, with no other
# directive falling back through them: one equal to default-src says nothing, so it is
# left out. Every other one is kept. The -elem and -attr variants fall back to their plain
# directive, frame-src and worker-src to child-src, and worker-src on to script-src
# before default-src — so leaving one of them, or child-src, out could hand a directive
# another one's sources.
_REDUNDANT_WHEN_EQUAL: Final = frozenset(
    {
        "script-src",
        "style-src",
        "img-src",
        "font-src",
        "connect-src",
        "media-src",
        "object-src",
        "manifest-src",
    }
)

# A browser checks a <script> element against script-src-elem when the policy sets it,
# so a script's nonce or hash has to reach that one too; likewise for styles.
_SIGNED_BY: Final[Mapping[str, str]] = {
    "script-src": "script-src",
    "script-src-elem": "script-src",
    "style-src": "style-src",
    "style-src-elem": "style-src",
}
_MADE_FROM_DEFAULT_SRC: Final = ("script-src", "style-src")


@final
class DirectiveSet:
    """The directives of one policy, checked once and written on every response.

    A browser ignores a directive it does not know and one whose value it
    cannot read, so a misspelt name would leave a page unprotected without a
    word. Every directive is therefore checked against the table of the ones
    there are, and the shape of value each takes, when the set is built.

    Each value is checked too: it is written into the header as it is, so one
    holding whitespace, ``;``, ``,`` or a character other than visible ASCII
    would split into other values, other directives or another policy — or, a
    line break, end the header — and is refused. So is ``'none'`` beside any
    other value: a browser ignores it there, so it closes nothing.

    Sources are written as given: :meth:`Policy.from_mapping
    <xtr_csp.Policy.from_mapping>` quotes the keywords, nonces and hashes of a
    configured policy first.
    """

    __slots__ = ("_directives",)

    def __init__(self, directives: Mapping[str, Sequence[str] | bool | str]) -> None:
        """Check ``directives`` and keep them in the order given.

        Args:
            directives: Each directive's value: its sources, URIs or tokens; a
                reporting group's name for ``report-to``; ``True`` or ``False``
                for a directive that takes no value.

        Raises:
            InvalidDirectiveError: A directive does not exist, its value is not
                one it takes, a value is not one the header can carry, or
                ``'none'`` stands beside another value.
        """
        self._directives: dict[str, tuple[str, ...]] = {}
        for name, value in directives.items():
            tokens = _tokens(name, value)
            if tokens is not None:
                self._directives[name] = tokens

    def __contains__(self, name: str) -> bool:
        """Tell whether the policy sets the directive ``name``; a flag turned off it does not."""
        return name in self._directives

    def build_header_value(self, signatures: Mapping[str, Sequence[str]]) -> str:
        """Return the header value, with the page's nonces and hashes added.

        A script's signatures join ``script-src`` and ``script-src-elem``, and
        a style's join their style counterparts. Two kinds of directive are
        left as they are:

        - one that is ``'none'`` alone, which the application closed on
          purpose: a signature would make the browser ignore ``'none'`` and run
          the signed code. :meth:`Policy.merge_into
          <xtr_csp.Policy.merge_into>` differs here, and opens it;
        - one that already runs every inline script, through
          ``'unsafe-inline'`` and no nonce or hash, since a signature would make
          the browser ignore ``'unsafe-inline'``.

        ``script-src`` or ``style-src`` left out, with signatures to carry, is
        made from ``default-src`` — the browser would otherwise check the
        signed code against ``default-src``, which does not name them — unless
        ``default-src`` is one of the two kinds above. ``'unsafe-inline'`` is
        never added. A directive with no signatures that only repeats
        ``default-src``, and that the browser would fall back from straight to
        it, is left out.

        Args:
            signatures: The quoted nonces and hashes (``'nonce-…'``,
                ``'sha256-…'``) the page's inline code needs, under
                ``script-src`` and ``style-src``.
        """
        default_src = self._directives.get(_DEFAULT_SRC)
        parts: list[str] = []
        for name, sources in self._directives.items():
            signed_by = _SIGNED_BY.get(name)
            signed = () if signed_by is None else signatures.get(signed_by, ())
            if signed and _takes_signatures(sources):
                parts.append(_serialise(name, sign(sources, signed, add_unsafe_inline=False)))
            elif name not in _REDUNDANT_WHEN_EQUAL or sources != default_src:
                parts.append(_serialise(name, sources))
        for name in self._made_from_default_src():
            signed = signatures.get(name, ())
            if signed:
                made = sign(self._directives[_DEFAULT_SRC], signed, add_unsafe_inline=False)
                parts.append(_serialise(name, made))
        return "; ".join(parts)

    def accepts_signatures(self) -> bool:
        """Tell whether a nonce or hash would join any directive of the header built.

        A policy whose script and style directives are all ``'none'`` alone,
        or all run every inline script already, has no use for a nonce: one
        minted for it would be carried by no directive.
        """
        signable = (sources for name, sources in self._directives.items() if name in _SIGNED_BY)
        return bool(self._made_from_default_src()) or any(map(_takes_signatures, signable))

    def _made_from_default_src(self) -> tuple[str, ...]:
        """Return the directives signatures would make from ``default-src``, as they are unset."""
        default_src = self._directives.get(_DEFAULT_SRC)
        if default_src is None or not _takes_signatures(default_src):
            return ()
        return tuple(name for name in _MADE_FROM_DEFAULT_SRC if name not in self._directives)


def _takes_signatures(sources: Sequence[str]) -> bool:
    """Tell whether a nonce or hash joins a directive with ``sources`` when a header is built."""
    return not is_closed(sources) and not authorizes_inline(sources)


def _tokens(name: str, value: Sequence[str] | bool | str) -> tuple[str, ...] | None:
    """Return what the header writes after ``name``, or ``None`` for a directive turned off."""
    kind = _KINDS.get(name)
    if kind is None:
        raise InvalidDirectiveError(name, _unknown(name))
    match kind:
        case _Kind.NO_VALUE:
            if not isinstance(value, bool):
                raise InvalidDirectiveError(name, "it takes True or False")
            return () if value else None
        case _Kind.REPORTING_GROUP:
            if not isinstance(value, str) or not value:
                raise InvalidDirectiveError(name, "it takes a reporting group name")
            return _carried(name, (value,))
        case _Kind.OPTIONAL_LIST:
            return _list(name, value)
        case _Kind.LIST:
            tokens = _list(name, value)
            if not tokens:
                raise InvalidDirectiveError(name, "it takes at least one value")
            return tokens
        case _:  # pragma: no cover -- exhaustive over the kinds of directive
            assert_never(kind)


def _list(name: str, value: Sequence[str] | bool | str) -> tuple[str, ...]:
    # A lone string is a sequence of characters, not of sources: refused, never split.
    if isinstance(value, bool | str):
        raise InvalidDirectiveError(name, "it takes a list of values")
    tokens = _carried(name, tuple(value))
    if len(tokens) > 1 and any(token.lower() == _NONE for token in tokens):
        raise InvalidDirectiveError(
            name,
            "'none' allows nothing only standing alone; beside another value a browser"
            " ignores it, so write it alone or leave it out",
        )
    return tokens


def _carried(name: str, tokens: tuple[str, ...]) -> tuple[str, ...]:
    """Return ``tokens``, refusing one the header would not carry as one value."""
    for token in tokens:
        if _VALUE.fullmatch(token) is None:
            raise InvalidDirectiveError(
                name,
                f"{token!r} is not one value a header can carry: a value is visible ASCII"
                " characters, with no whitespace, ';' or ','",
            )
    return tokens


def _unknown(name: str) -> str:
    reason = "it is not a content security policy directive"
    closest = difflib.get_close_matches(name, _KINDS, n=1)
    return f'{reason}; did you mean "{closest[0]}"?' if closest else reason


def _serialise(name: str, tokens: Sequence[str]) -> str:
    return " ".join((name, *tokens))

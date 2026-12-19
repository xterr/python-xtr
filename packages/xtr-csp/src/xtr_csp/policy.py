"""A content security policy, built from configuration or merged into a header already written."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from ._signing import authorizes_inline, sign
from .content_security_policy_parser import ContentSecurityPolicyParser
from .directive_set import DirectiveSet

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["Policy"]

_DEFAULT_SRC: Final = "default-src"
_MERGED: Final = ("script-src", "style-src")


@final
class Policy:
    """One content security policy: the directives a response's header is built from.

    A policy is either one the application configures, which
    :meth:`from_mapping` builds, or one some response already carries, which
    :meth:`merge_into` lets more inline code through without rebuilding it.
    """

    __slots__ = ("_directives",)

    def __init__(self, directives: DirectiveSet) -> None:
        """Hold ``directives``."""
        self._directives = directives

    @property
    def directives(self) -> DirectiveSet:
        """The directives the policy's header is built from."""
        return self._directives

    @classmethod
    def from_mapping(cls, directives: Mapping[str, Sequence[str] | bool | str]) -> Policy:
        """Build a policy from configuration, quoting its keywords, nonces and hashes.

        Args:
            directives: Each directive's value, as :class:`DirectiveSet` takes
                it, with keywords such as ``self`` and ``none`` written bare.

        Raises:
            InvalidDirectiveError: A directive does not exist, or its value is
                not one it takes.
        """
        parser = ContentSecurityPolicyParser()
        return cls(
            DirectiveSet(
                {
                    name: value
                    if isinstance(value, bool | str)
                    else parser.parse_source_list(value)
                    for name, value in directives.items()
                }
            )
        )

    @staticmethod
    def merge_into(
        header_value: str, signatures: Mapping[str, Sequence[str]], add_unsafe_inline: bool
    ) -> str:
        """Return ``header_value`` with ``signatures`` let through its script and style directives.

        A response may already carry a policy something else wrote, which a
        page's inline code added afterwards must still pass. Each of
        ``script-src`` and ``script-src-elem`` gets the ``script-src``
        signatures, and each of ``style-src`` and ``style-src-elem`` the
        ``style-src`` ones:

        - an ``-elem`` directive the header does not set is skipped, since the
          browser falls back to the plain one;
        - a plain directive the header does not set is made from
          ``default-src`` when there is one, and skipped when there is not;
        - a directive that already runs every inline script, through
          ``'unsafe-inline'`` and no nonce or hash, is left as it is;
        - any other becomes its sources without ``'none'``, then
          ``'unsafe-inline'`` when ``add_unsafe_inline`` is true, then the
          signatures it does not already hold.

        A directive that is ``'none'`` alone is opened too, unlike in
        :meth:`DirectiveSet.build_header_value
        <xtr_csp.DirectiveSet.build_header_value>`, which keeps it closed: the
        code merged in is the caller's own — a debug toolbar injected into a
        page in development — and must run whatever policy the page carries.

        ``add_unsafe_inline`` is for a browser that knows no nonces: it runs
        the code through ``'unsafe-inline'``, which one that knows them
        ignores beside a nonce.

        Args:
            header_value: The policy as the response's header carries it.
            signatures: The quoted nonces and hashes, under ``script-src`` and
                ``style-src``.
            add_unsafe_inline: Whether to add ``'unsafe-inline'`` before the
                signatures.
        """
        directives = _parse(header_value)
        for plain in _MERGED:
            signed = signatures.get(plain, ())
            if not signed:
                continue
            for name in (plain, f"{plain}-elem"):
                sources = directives.get(name)
                if sources is None:
                    if name != plain or _DEFAULT_SRC not in directives:
                        continue
                    sources = directives[_DEFAULT_SRC]
                if authorizes_inline(sources):
                    continue
                directives[name] = sign(sources, signed, add_unsafe_inline)
        return "; ".join(" ".join((name, *sources)) for name, sources in directives.items())


def _parse(header_value: str) -> dict[str, tuple[str, ...]]:
    directives: dict[str, tuple[str, ...]] = {}
    for part in header_value.split(";"):
        tokens = part.split()
        if tokens:
            directives[tokens[0].lower()] = tuple(tokens[1:])
    return directives

"""``{% trans_default_domain %}``: the domain the messages after it are read from."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, assert_never, cast, final, override

import jinja2.ext
from jinja2 import nodes
from jinja2.lexer import TOKEN_BLOCK_BEGIN, TOKEN_BLOCK_END, TOKEN_NAME, Token

from .trans_tag import TransTag

if TYPE_CHECKING:
    from collections.abc import Iterator

    from jinja2.lexer import TokenStream
    from jinja2.parser import Parser

__all__ = ["TransDefaultDomainTag"]

_END: Final = "endtrans_default_domain"
"""The tag closing a default domain, written where the block or the template holding it ends."""


@final
class TransDefaultDomainTag(jinja2.ext.Extension):
    """``{% trans_default_domain 'admin' %}``: later messages are read from ``admin``.

    It applies to every ``trans`` filter and ``{% trans %}`` tag after it naming no domain of
    their own, up to the end of the block it is written in — or of the template, written
    outside any block, the blocks of the template included. It is settled as the template
    compiles: a template it includes, or the layout it extends, keeps its own default. A later
    one replaces it from there on.

    Write it at the top level of a template or of a block, not inside another tag: it ends
    where its block or its template does.
    """

    tags = {"trans_default_domain"}  # noqa: RUF012 — the engine reads the tags from this class attribute

    @override
    def filter_stream(self, stream: TokenStream) -> Iterator[Token]:
        """Close every default domain right before the end of the block it is set in.

        A domain set outside any block is closed at the end of the template.
        """
        depth = 0
        opened_at: list[int] = []
        begin: Token | None = None
        for token in stream:
            if begin is None:
                if token.type == TOKEN_BLOCK_BEGIN:
                    begin = token
                else:
                    yield token
                continue
            if token.test("name:endblock"):
                while opened_at and opened_at[-1] == depth:
                    _ = opened_at.pop()
                    yield from _closing(token.lineno)
                depth -= 1
            elif token.test("name:block"):
                depth += 1
            elif token.test("name:trans_default_domain"):
                opened_at.append(depth)
            yield begin
            yield token
            begin = None
        for _ in opened_at:
            yield from _closing(stream.current.lineno)

    @override
    def parse(self, parser: Parser) -> list[nodes.Node]:
        """Read the domain, then the messages it applies to, giving it to those naming none."""
        _ = next(parser.stream)
        domain = parser.parse_expression()
        body = parser.parse_statements((f"name:{_END}",), drop_needle=True)
        for statement in body:
            for call in statement.find_all((nodes.Filter, nodes.Call)):
                _default_domain(call, domain)
        return body


def _closing(lineno: int) -> Iterator[Token]:
    """Yield the tag closing a default domain."""
    yield Token(lineno, TOKEN_BLOCK_BEGIN, "{%")
    yield Token(lineno, TOKEN_NAME, _END)
    yield Token(lineno, TOKEN_BLOCK_END, "%}")


def _default_domain(node: nodes.Filter | nodes.Call, domain: nodes.Expr) -> None:
    """Hand ``domain`` to ``node`` when it translates a message and names no domain.

    A ``trans`` filter names one as its second argument, or as ``domain``; a trans tag as
    ``from``. A filter unpacking its arguments is left alone: what it passes is not known.
    """
    match node:
        case nodes.Filter():
            translates = node.name == "trans" and node.dyn_args is None and node.dyn_kwargs is None
            # The parser writes keywords there; the engine's annotation says pairs.
            keywords = cast("list[nodes.Keyword]", node.kwargs)
            named = len(node.args) > 1
        case nodes.Call():
            translates = TransTag.translates(node)
            keywords = node.kwargs
            named = False
        case _:  # pragma: no cover -- exhaustive over Filter | Call
            # A kind of node added to the search without a case fails the type check here.
            assert_never(node)
    if translates and not named and all(keyword.key != "domain" for keyword in keywords):
        keywords.append(nodes.Keyword("domain", domain, lineno=node.lineno))

"""``{% trans %}``: a message written in the template, translated where it stands."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import TYPE_CHECKING, Final, cast, final, override

import jinja2
import jinja2.ext
from jinja2 import nodes
from markupsafe import Markup, escape
from xtr_translation_contracts import TranslatableInterface

from xtr_jinja.exception import LogicError

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from jinja2.nodes import EvalContext
    from jinja2.parser import Parser

__all__ = ["TRANS_ATTRIBUTE", "TransTag"]

TRANS_ATTRIBUTE: Final = "xtr_jinja_trans"
"""The environment attribute holding the ``trans`` filter the tag translates through.

Called as the filter is: the message, its parameters, its domain, its locale and its count.
"""

# A placeholder: a name between percent signs, the first not doubled — ``%%`` is a percent sign.
_PLACEHOLDER: Final = re.compile(r"(?<!%)%([^%]+)%")


@final
class TransTag(jinja2.ext.Extension):
    """``{% trans %}``: the text up to ``{% endtrans %}`` is the message, translated.

    Every clause is optional, and they come in this order::

        {% trans count n with {'%name%': name} from 'shop' into 'fr' %}
            %count% apples for %name%
        {% endtrans %}

    The message is the text, trimmed, ``%%`` read as ``%``; it holds no variable. A
    placeholder such as ``%name%`` takes the template variable of its name, unless ``with``
    gives it; ``count`` picks the plural form and fills ``%count%``. In an escaped template
    the translation is markup — it may hold HTML — and every parameter but a number is
    escaped before it is written in, a translatable one once it is translated.

    The translator is the one the translation extension holds, read from the environment.
    """

    tags = {"trans"}  # noqa: RUF012 — the engine reads the tags from this class attribute

    @override
    def parse(self, parser: Parser) -> nodes.Node:
        """Read the clauses and the message, and write the call translating it.

        Raises:
            TemplateSyntaxError: When a clause is unknown or out of order, or the message is
                not plain text.
        """
        lineno = next(parser.stream).lineno
        clauses: dict[str, nodes.Expr] = {}
        for keyword in ("count", "with", "from", "into"):
            if parser.stream.skip_if(f"name:{keyword}"):
                clauses[keyword] = parser.parse_expression()
        if not parser.stream.current.test("block_end"):
            parser.fail(
                'Unexpected token: the trans tag takes "count", "with", "from" and "into", in '
                "that order.",
                parser.stream.current.lineno,
            )
        body = parser.parse_statements(("name:endtrans",), drop_needle=True)
        message = _text_of(body, parser, lineno)
        defaults = [
            nodes.Pair(nodes.Const(f"%{name}%"), nodes.Name(name, "load"))
            for name in dict.fromkeys(cast("list[str]", _PLACEHOLDER.findall(message)))
            if name.isidentifier() and not (name == "count" and "count" in clauses)
        ]
        options = [
            nodes.Keyword(option, clauses[keyword])
            for keyword, option in (("from", "domain"), ("into", "locale"), ("count", "count"))
            if keyword in clauses
        ]
        call = self.call_method(
            "translate",
            [
                nodes.Const(message.strip().replace("%%", "%")),
                nodes.Dict(defaults),
                clauses.get("with", nodes.Dict([])),
            ],
            options,
            lineno=lineno,
        )
        return nodes.Output([call], lineno=lineno)

    @staticmethod
    def translates(node: nodes.Call) -> bool:
        """Tell whether ``node`` is the call a trans tag compiles to."""
        called = node.node
        return (
            isinstance(called, nodes.ExtensionAttribute)
            and called.identifier == TransTag.identifier
            and called.name == "translate"
        )

    @jinja2.pass_eval_context
    def translate(  # noqa: PLR0913 — the tag's message, its parameters and its three clauses
        self,
        eval_context: EvalContext,
        message: str,
        defaults: Mapping[str, object],
        parameters: Mapping[str, object],
        *,
        domain: str | None = None,
        locale: str | None = None,
        count: int | None = None,
    ) -> str:
        """Return ``message`` translated: what a trans tag compiles to, not for templates.

        Raises:
            LogicError: When the environment has no translation extension.
        """
        found = vars(self.environment).get(TRANS_ATTRIBUTE)
        if found is None:
            raise LogicError(
                "The trans tag translates through the translation extension: build the "
                "environment with it."
            )
        trans = cast("Callable[..., str]", found)
        merged = {**defaults, **parameters}
        if not eval_context.autoescape:
            return trans(message, merged, domain, locale, count)
        escaped = {name: _escaped(value, trans, locale) for name, value in merged.items()}
        # The count is written in as ``%count%`` too: a template may hand it a string.
        counted = None if count is None else _escaped(count, trans, locale)
        return Markup(trans(message, escaped, domain, locale, counted))  # noqa: S704 — the translation is the application's own text, its parameters and count escaped


def _text_of(body: list[nodes.Node], parser: Parser, lineno: int) -> str:
    """Return the text ``body`` holds, refusing anything else.

    Raises:
        TemplateSyntaxError: When ``body`` holds more than text — a variable, a tag.
    """
    match body:
        case []:
            return ""
        case [nodes.Output(nodes=[nodes.TemplateData(data=str() as text)])]:
            return text
        case _:
            raise jinja2.TemplateSyntaxError(
                "A message inside a trans tag must be a simple text.",
                lineno,
                parser.name,
                parser.filename,
            )


def _escaped(value: object, trans: Callable[..., str], locale: str | None) -> object:
    """Return ``value`` escaped, unless it is a number.

    A number stays one, so ``%count%`` still picks a plural form. A translatable is
    translated through ``trans`` into ``locale`` first, and its translation escaped: written
    in as it is, its text and its own parameters would reach the markup unescaped.
    """
    match value:
        case int() | float() | Decimal():
            return value
        case TranslatableInterface():
            return escape(trans(value, None, None, locale, None))
        case _:
            return escape(value)

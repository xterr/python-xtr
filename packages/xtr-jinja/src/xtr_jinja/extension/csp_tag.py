"""``{% csp_script %}`` and ``{% csp_style %}``: inline code the content security policy allows."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Literal, assert_never, cast, final, override

import jinja2.ext
from jinja2 import nodes

from xtr_jinja.exception import LogicError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from jinja2.parser import Parser
    from xtr_csp import PolicyContext

__all__ = ["CSP_ATTRIBUTE", "CspTag"]

CSP_ATTRIBUTE: Final = "xtr_jinja_csp"
"""The environment attribute holding how the tags reach the request's policy context.

A coroutine function called with nothing, not a context: the context belongs to the unit of work
the template renders in, and the environment serves every one.
"""


@final
class CspTag(jinja2.ext.Extension):
    """``{% csp_script %}`` and ``{% csp_style %}``: the inline element they enclose, allowed.

    What the tag encloses renders as written, and the hash of the code inside the one
    ``<script>`` or ``<style>`` element it holds joins the request's policy, so the browser runs
    exactly that code::

        {% csp_script %}<script>start({{ settings|tojson }})</script>{% endcsp_script %}

    The hash is of the code as rendered, its variables written in. A policy is sent with the
    response's headers, which a streamed template renders after: there the tag raises the
    policy context's ``PolicySealedError``, and the element needs the ``csp_nonce()`` instead.
    The tag renders through an async environment only.
    """

    tags = {"csp_script", "csp_style"}  # noqa: RUF012 — the engine reads the tags from this class attribute

    @override
    def parse(self, parser: Parser) -> nodes.Node:
        """Read what the tag encloses, up to its end tag, and write the call allowing it."""
        token = next(parser.stream)
        body = parser.parse_statements((f"name:end{token.value}",), drop_needle=True)
        kind = nodes.Const(token.value.removeprefix("csp_"))
        return nodes.CallBlock(self.call_method("allow", [kind]), [], [], body, lineno=token.lineno)

    async def allow(
        self, kind: Literal["script", "style"], caller: Callable[[], Awaitable[str]]
    ) -> str:
        """Return what ``caller`` renders, its ``kind`` element allowed: what a tag compiles to.

        Raises:
            LogicError: When the environment has no csp extension.
            InvalidInlineContentError: When what the tag encloses is not one ``kind`` element.
            PolicySealedError: When the request's policy was sent already.
        """
        found = vars(self.environment).get(CSP_ATTRIBUTE)
        if found is None:
            raise LogicError(
                "The csp_script and csp_style tags allow code through the csp extension: build "
                "the environment with it."
            )
        policy_context = await cast("Callable[[], Awaitable[PolicyContext]]", found)()
        body = await caller()
        match kind:
            case "script":
                policy_context.add_script(body)
            case "style":
                policy_context.add_style(body)
            case _:  # pragma: no cover -- exhaustive over the two tags
                assert_never(kind)
        return body

"""The template functions a page uploads the images and fonts it loads with."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import TYPE_CHECKING, Final, final, override

import jinja2
from markupsafe import Markup
from xtr_jinja import AbstractExtension

from xtr_gotenberg.builder.behavior.chromium import BUILDER_CONTEXT_KEY, AssetBehavior
from xtr_gotenberg.exception import LogicError
from xtr_gotenberg.stage._file_reference import sanitized_filename

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from jinja2.runtime import Context

__all__ = ["GotenbergJinjaExtension"]

_LEFT_AS_IS: Final = frozenset(" -_.")
"""What a CSS string keeps as it is besides letters and digits: nothing CSS or HTML reads."""


@final
class GotenbergJinjaExtension(AbstractExtension):
    """Adds the functions a page uploads the images and fonts it loads with.

    Each uploads the file at ``path`` beside the page — found as the builder's
    ``add_asset()`` finds it, in the application's asset directories — and writes what links
    the page to it:

    - ``gotenberg_asset(path)`` — the name the file is uploaded under, which the page loads it
      by: ``<img src="{{ gotenberg_asset('img/logo.png') }}">``;
    - ``gotenberg_font_face(path, name)`` — the ``@font-face`` rule giving the font the
      family ``name``, for a style element or a style sheet:
      ``<style>{{ gotenberg_font_face('fonts/inter.woff2', 'Inter') }}</style>``;
    - ``gotenberg_font_style_tag(path, name)`` — that rule, in a ``<style>`` element of its
      own.

    A rule is markup, written as it is: its family and file names are CSS-escaped, so neither
    ends its string, the rule or the style element around it. A function reaches the builder
    through the context of the template it is called from, where a builder rendering a page,
    a header or a footer puts it: a template rendered any other way cannot call them.
    """

    __slots__ = ()

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        """Return ``gotenberg_asset``, ``gotenberg_font_face`` and ``gotenberg_font_style_tag``."""
        return {
            "gotenberg_asset": _asset,
            "gotenberg_font_face": _font_face,
            "gotenberg_font_style_tag": _font_style_tag,
        }


@jinja2.pass_context
async def _asset(context: Context, path: str | os.PathLike[str]) -> str:
    """Upload the asset at ``path``; return the name the page links it by."""
    return await _uploaded(context, path, "gotenberg_asset")


@jinja2.pass_context
async def _font_face(context: Context, path: str | os.PathLike[str], name: str) -> Markup:
    """Upload the font at ``path``; return the rule giving it the family ``name``."""
    rule = _font_face_rule(await _uploaded(context, path, "gotenberg_font_face"), name)
    return Markup(rule)  # noqa: S704 — what the rule takes from its arguments is CSS-escaped


@jinja2.pass_context
async def _font_style_tag(context: Context, path: str | os.PathLike[str], name: str) -> Markup:
    """Upload the font at ``path``; return a style element giving it the family ``name``."""
    rule = _font_face_rule(await _uploaded(context, path, "gotenberg_font_style_tag"), name)
    return Markup(f"<style>{rule}</style>")  # noqa: S704 — the rule's arguments are CSS-escaped


async def _uploaded(context: Context, path: str | os.PathLike[str], function: str) -> str:
    """Upload the asset at ``path`` with the builder rendering the template; return its name.

    Finding the file looks at the disk, so the builder is handed it off the event loop.

    Raises:
        LogicError: When no builder renders the template ``function`` is called from.
        InvalidBuilderConfigurationError: When the asset is a URL, cannot be found, or shares
            its name with another asset.
    """
    rendered_by: object = context.get(BUILDER_CONTEXT_KEY)  # pyright: ignore[reportAny] — the engine types every variable of a context as Any
    match rendered_by:
        case AssetBehavior() as builder:
            _ = await asyncio.to_thread(builder.add_asset, path)
            # The name add_asset() uploads the file under, as Gotenberg keys it.
            return sanitized_filename(os.fspath(Path(path)))
        case _:
            raise LogicError(
                f"{function}() uploads a file beside the page a Gotenberg builder renders, and "
                "no builder renders this template: give it to a builder as a page, a header or "
                f"a footer, or link the file without {function}()"
            )


def _font_face_rule(file_name: str, name: str) -> str:
    """Return the ``@font-face`` rule giving the font uploaded as ``file_name`` family ``name``."""
    family, source = _css_string(name), _css_string(file_name)
    return f"@font-face {{ font-family: {family}; src: url({source}); }}"


def _css_string(value: str) -> str:
    """Return ``value`` as a quoted CSS string, each character CSS or HTML reads escaped.

    Such a character is written as its code point, in hexadecimal after a backslash, and a
    space ending the escape: a quote or a backslash cannot end the string, and a ``<`` cannot
    start a tag, so the string is as safe in a style element as in a style sheet.
    """
    escaped = "".join(
        character if character.isalnum() or character in _LEFT_AS_IS else f"\\{ord(character):x} "
        for character in value
    )
    return f'"{escaped}"'

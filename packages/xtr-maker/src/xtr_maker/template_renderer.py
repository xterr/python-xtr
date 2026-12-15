"""TemplateRenderer: a template and its values in, source that parses out."""

from __future__ import annotations

import ast
from typing import TYPE_CHECKING, Final, final

from xtr_jinja import EnvironmentOptions, create_environment

from .exception import GeneratedSourceError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_jinja import FilesystemLoader

__all__ = ["TemplateRenderer"]

_PYTHON_TEMPLATE: Final = ".py.jinja"
"""The ending of a template that renders Python source, which is parsed before it is used."""


@final
class TemplateRenderer:
    """Renders the makers' templates, and checks that Python source comes out.

    Templates are read through the loader given. In an application it is the jinja
    bundle's: this package's templates are ``@maker/<path>``, looked up in the
    application's ``templates/bundles/maker/`` before the package's own, so a copy there
    replaces a shipped template; ``@!maker/<path>`` is always the shipped one.

    The templates render through an environment of their own, not the application's:
    synchronous, compiled in memory only, and set for code. A value a template names but
    the maker did not pass is an error, never an empty string, and nothing is escaped: the
    output is code, not markup.

    Every template ending in ``.py.jinja`` is parsed once rendered. A template
    that renders source with a syntax error — through its own fault or a value
    passed to it — raises :class:`GeneratedSourceError` rather than handing the
    application a module that fails at import.
    """

    __slots__ = ("_environment",)

    def __init__(self, loader: FilesystemLoader) -> None:
        """Read templates through ``loader``."""
        self._environment = create_environment(
            EnvironmentOptions(
                strict_variables=True,
                autoescape=False,
                cache_dir=None,
                trim_blocks=True,
                lstrip_blocks=True,
                keep_trailing_newline=True,
                enable_async=False,
            ),
            loader,
            extensions=(),
            globals_={},
        )

    def render(self, template: str, context: Mapping[str, object]) -> str:
        """Render ``template`` with ``context``.

        Args:
            template: The template's name, such as ``@maker/message/message.py.jinja``.
            context: The values the template reads.

        Returns:
            The rendered text.

        Raises:
            GeneratedSourceError: When ``template`` ends in ``.py.jinja`` and
                what it rendered does not parse as Python.
            jinja2.TemplateNotFound: When the loader finds no template of that name.
            jinja2.UndefinedError: When the template reads a value ``context``
                does not hold.
        """
        source = self._environment.get_template(template).render(context)
        if template.endswith(_PYTHON_TEMPLATE):
            try:
                _ = ast.parse(source, filename=template)
            except SyntaxError as error:
                raise GeneratedSourceError(template, error.msg, error.lineno) from error
        return source

"""Whether a template's output is escaped, guessed from the template's file name.

The engine knows a single escaping mode, HTML, so a template is either HTML-escaped or not
escaped at all. Plain text and Python source are not HTML, and neither are stylesheets,
scripts nor JSON: HTML escaping would corrupt them instead of making them safe, so they
render unescaped and must escape whatever they embed themselves. Everything else — HTML,
XML, an unknown extension, no extension at all, a template built from a string — is
escaped, because an unescaped value in HTML is the costly mistake.
"""

from __future__ import annotations

import posixpath
from typing import Final, final

__all__ = ["FileExtensionEscapingStrategy"]

_TEMPLATE_EXTENSIONS: Final = frozenset({".j2", ".jinja"})
_UNESCAPED_EXTENSIONS: Final = frozenset({".txt", ".py", ".css", ".js", ".json"})


@final
class FileExtensionEscapingStrategy:
    """Picks, per template, whether its output is HTML-escaped.

    Pass :meth:`guess` as the environment's ``autoescape`` so the choice follows each
    template's name rather than holding one setting for every template.
    """

    __slots__ = ()

    @staticmethod
    def guess(name: str | None) -> bool:
        """Return whether the template ``name`` has its output HTML-escaped.

        The template suffix (``.j2`` or ``.jinja``) only says the file is a template, so
        the extension before it is the one that names what the template produces:
        ``toolbar.css.j2`` renders a stylesheet.

        Args:
            name: The template's name, or ``None`` for a template built from a string.

        Returns:
            ``False`` for text, Python, stylesheet, script and JSON templates; ``True``
            for any other template.
        """
        if name is None:
            return True
        root, extension = posixpath.splitext(name)
        if extension in _TEMPLATE_EXTENSIONS:
            extension = posixpath.splitext(root)[1]
        return extension not in _UNESCAPED_EXTENSIONS

"""The Markdown files a page turns into HTML, uploaded beside it."""

from __future__ import annotations

import os
from abc import ABC
from pathlib import PurePath
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

from ._part_behavior import PartBehavior

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

__all__ = ["MarkdownFilesBehavior"]

_MARKDOWN: Final = "markdown"
_EXTENSION: Final = ".md"

# Gotenberg takes a downloaded file, or one unpacked from an archive, as if it had been
# uploaded: the Markdown files may be among them, which the builder cannot see.
_MARKDOWN_GIVING_FIELDS: Final = ("downloadFrom", "archives")


class MarkdownFilesBehavior(PartBehavior, ABC):
    """Markdown files sent under ``files``, each under its own name, beside the page.

    Gotenberg turns each into HTML where the page names it with ``{{ toHTML "notes.md" }}``.
    A page rendered from a template keeps that action out of the template's own syntax —
    ``{% raw %}{{ toHTML "notes.md" }}{% endraw %}`` — so it reaches Gotenberg as it is.

    A builder mixing this in calls :meth:`_require_markdown` from its ``_validate()``: the
    Markdown routes cannot do without a Markdown file.
    """

    def files(self, *paths: str | os.PathLike[str]) -> Self:
        """Give the Markdown files the page holds, in place of any given before.

        Each is sent under its own name, which the page's ``toHTML`` action names it by. A
        file is found as it is given — finding it looks at the file system, on the calling
        thread: from a coroutine, call this through :func:`asyncio.to_thread` — and read only
        as the request goes out.

        Args:
            *paths: Each file's path: absolute, or relative to the asset directories. The
                same file given twice is sent once. None at all sends none.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When a file is no ``.md`` file, a URL, cannot be
                found, or shares its name with another — the page could not tell them apart.
                The files given before are then kept.
        """
        found: dict[str, MultipartFile] = {}
        for path in paths:
            markdown = self._markdown_file(path)
            if found.get(markdown.filename, markdown) != markdown:
                raise InvalidBuilderConfigurationError(
                    f"Another Markdown file is uploaded as {markdown.filename!r}, and the page "
                    f"names each by its name: give {os.fspath(path)!r} a name of its own"
                )
            found[markdown.filename] = markdown
        self._set_parts(_MARKDOWN, found)
        return self

    def _require_markdown(self) -> None:
        """Refuse a request giving no Markdown file, uploaded, downloaded or unpacked.

        Raises:
            MissingRequiredFieldError: When no Markdown file is given in any of these ways.
        """
        bag = self.get_body_bag()
        if not self._parts_in(_MARKDOWN) and all(
            bag.get(field) is None for field in _MARKDOWN_GIVING_FIELDS
        ):
            raise MissingRequiredFieldError(
                "The route needs a Markdown file: give it with files(), or have Gotenberg "
                "fetch it with download_from()"
            )

    def _markdown_file(self, path: str | os.PathLike[str]) -> MultipartFile:
        """Return the Markdown file at ``path``, as uploaded.

        Raises:
            InvalidBuilderConfigurationError: When it is no ``.md`` file, a URL, or cannot be
                found.
        """
        named = os.fspath(path)
        # Gotenberg reads a file as Markdown by its extension, in any case.
        if PurePath(named).suffix.lower() != _EXTENSION:
            raise InvalidBuilderConfigurationError(
                f"Gotenberg reads Markdown from .md files only; {named!r} given"
            )
        return upload(self._existing_file(path))

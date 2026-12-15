"""The page a chromium route prints or captures: ``index.html``."""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, Final, Self

from xtr_gotenberg.exception import MissingRequiredFieldError

from ._part_behavior import PartBehavior

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping

__all__ = ["ContentBehavior"]

_INDEX: Final = "index.html"


class ContentBehavior(PartBehavior, ABC):
    """The page, sent under ``files`` as ``index.html``: from a template, as HTML, or a file.

    Each setter replaces the page given before, whichever way it was given. The page loads
    the assets uploaded beside it by their names alone (``<img src="logo.png">``); a template
    uploads those it links to as it renders, through the template helpers.

    A builder mixing this in calls :meth:`_require_content` from its ``_validate()``: the
    routes printing or capturing a page cannot do without one.
    """

    def content(self, template: str, context: Mapping[str, object] | None = None) -> Self:
        """Give the page as a template, rendered when the document is asked for.

        The template is given the builder under
        :data:`~xtr_gotenberg.builder.behavior.chromium.BUILDER_CONTEXT_KEY`, so its helpers
        upload the assets it links to.

        Args:
            template: The template's name, as the template renderer finds it. An empty name
                sends no page.
            context: The variables the template reads, copied now.

        Returns:
            This builder.

        Raises:
            GotenbergRuntimeError: When the builder has no template renderer: xtr-jinja is not
                installed.
            InvalidBuilderConfigurationError: When ``context`` uses the name the builder is
                given under.
        """
        self._set_template(_INDEX, template, context)
        return self

    def content_raw(self, html: str) -> Self:
        """Give the page as HTML.

        Args:
            html: The page. Empty, no page is sent.

        Returns:
            This builder.
        """
        self._set_html(_INDEX, html)
        return self

    def content_file(self, path: str | os.PathLike[str]) -> Self:
        """Give the page as an HTML file, uploaded as ``index.html`` whatever its name.

        The file is found now — a relative path in the asset directories — and read only as
        the request goes out. Finding it looks at the file system on the calling thread: from
        a coroutine, call this through :func:`asyncio.to_thread`.

        Args:
            path: The file: absolute, or relative to the asset directories.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``path`` is a URL, or no file is found where
                it says.
        """
        self._set_html_file(_INDEX, path)
        return self

    def _require_content(self) -> None:
        """Refuse a request giving no page.

        Raises:
            MissingRequiredFieldError: When no page was given.
        """
        if not self._parts_in(_INDEX):
            raise MissingRequiredFieldError(
                "The route needs a page: give it with content(), content_raw() or content_file()"
            )

"""Which panels a profile has, and what each block of a panel renders to."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from jinja2 import StrictUndefined, TemplateNotFound
from markupsafe import Markup
from xtr_jinja import FileExtensionEscapingStrategy, TemplateRenderer

from xtr_web_profiler.exception.template_not_found_error import TemplateNotFoundError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from jinja2 import Environment
    from xtr_http_kernel.data_collector import DataCollectorTemplates
    from xtr_http_kernel.profiler import Profile, Profiler

__all__ = ["TemplateManager"]


@final
class TemplateManager:
    """Pairs a profile's collectors with their panel templates, and renders a template's blocks.

    A panel template defines up to four blocks — ``toolbar`` (the toolbar
    item), ``menu`` (the profile page's menu entry), ``panel`` (the panel
    itself) and ``head`` (anything the panel needs in the page head) — and
    each is rendered on its own, so the toolbar and the profile page draw
    from one template per collector.

    A name a page or a block reads and nobody passed fails the rendering,
    however lenient the application keeps its own templates: a panel reading
    what its collector never kept shows the error, not an empty table.
    """

    __slots__ = ("_environment", "_renderer", "_templates")

    def __init__(self, environment: Environment, templates: DataCollectorTemplates) -> None:
        """Render through ``environment`` the panels ``templates`` names.

        Args:
            environment: The application's async template environment. The pages render
                through an overlay of it — its loader and extensions, with templates loaded
                on their own — where an undefined name is an error and every page escapes
                by its file name, whatever escaping the application chose for its own
                templates; the environment itself is left as it is.
            templates: The panel template of each collector.
        """
        # Escaping and whitespace are compiled into a template, so the overlay pins the options
        # the pages are written for and keeps no compiled template on disk, where it would share
        # keys with the application's. In memory, an overlay starts with an empty cache of its own.
        self._environment = environment.overlay(
            undefined=StrictUndefined,
            autoescape=FileExtensionEscapingStrategy.guess,
            trim_blocks=True,
            lstrip_blocks=True,
            bytecode_cache=None,
        )
        self._renderer = TemplateRenderer(self._environment)
        self._templates = templates

    def get_names(self, profile: Profile, profiler: Profiler) -> list[tuple[str, str]]:
        """Return the ``(collector, template)`` pairs of ``profile``'s panels, in panel order.

        A panel is shown when its collector is registered and kept data in
        this profile.

        Raises:
            TemplateNotFoundError: When a collector names a template that does
                not exist.
        """
        names: list[tuple[str, str]] = []
        for name, template in self._templates.entries:
            if not (profiler.has(name) and profile.has_collector(name)):
                continue
            try:
                _ = self._environment.get_template(template)
            except TemplateNotFound as error:
                raise TemplateNotFoundError(name, template) from error
            names.append((name, template))
        return names

    async def render_block(
        self, template: str, block: str, context: Mapping[str, object]
    ) -> Markup:
        """Return ``block`` of ``template`` rendered with ``context``; empty when it has none."""
        html = await self._renderer.render_block(template, block, context)
        # Rendered by an autoescaping environment: every value in it was escaped already.
        return Markup(html)  # noqa: S704 — escaped by the environment

    async def render(self, template: str, context: Mapping[str, object]) -> str:
        """Return the whole of ``template`` rendered with ``context``."""
        return await self._renderer.render(template, context)

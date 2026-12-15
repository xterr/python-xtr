"""A renderer of the templates this package ships, built by hand as the jinja bundle builds it."""

from __future__ import annotations

from pathlib import Path

from xtr_jinja import FilesystemLoader

import xtr_maker
from xtr_maker import TemplateRenderer

__all__ = ["shipped_renderer"]

_SHIPPED = str(Path(xtr_maker.__file__).parent / "templates")


def shipped_renderer() -> TemplateRenderer:
    """Return a renderer reaching ``@maker/<path>``: the shipped templates, no copy over them."""
    loader = FilesystemLoader()
    loader.set_paths([_SHIPPED], "maker")
    return TemplateRenderer(loader)

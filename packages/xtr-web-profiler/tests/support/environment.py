"""The application's template environment, built by hand as the jinja bundle builds it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from xtr_jinja import EnvironmentOptions, FilesystemLoader, create_environment

import xtr_web_profiler
from xtr_web_profiler.templating import WebProfilerExtension

if TYPE_CHECKING:
    import jinja2

__all__ = ["environment"]

_TEMPLATES = str(Path(xtr_web_profiler.__file__).parent / "templates")


def environment(file_link_format: str | None = None) -> jinja2.Environment:
    """Return an async environment reaching ``@web_profiler/...``, with the profiler's filters.

    An undefined name renders empty in it, as in an application that left its templates
    lenient: whatever is strict about the profiler's pages is the profiler's own doing.
    """
    loader = FilesystemLoader()
    loader.set_paths([_TEMPLATES], "web_profiler")
    return create_environment(
        EnvironmentOptions(trim_blocks=True, lstrip_blocks=True),
        loader,
        [WebProfilerExtension(file_link_format)],
        {},
    )

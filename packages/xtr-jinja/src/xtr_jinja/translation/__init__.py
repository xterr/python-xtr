"""Finding the messages templates translate, for the translation commands.

:class:`TemplateExtractor` reads templates the way the translation extractors read code: the
translation bundle runs it beside them when both bundles are active.
"""

from __future__ import annotations

from .template_extractor import TemplateExtractor

__all__ = ["TemplateExtractor"]

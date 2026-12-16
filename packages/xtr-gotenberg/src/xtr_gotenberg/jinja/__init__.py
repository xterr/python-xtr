"""The template functions a page uploads the images and fonts it loads with.

:class:`GotenbergJinjaExtension` adds them to an xtr-jinja environment, for the pages, headers
and footers a builder renders from templates. The gotenberg bundle registers it while the jinja
bundle is active; an environment built by hand takes it among its extensions. Importing this
package imports xtr-jinja, which the application installs.
"""

from __future__ import annotations

from .gotenberg_jinja_extension import GotenbergJinjaExtension

__all__ = ["GotenbergJinjaExtension"]

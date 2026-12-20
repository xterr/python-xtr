"""The asset packages, by name: how the URL of each file a page loads is made, and who serves it.

- ``app`` — the Vite build of ``frontend/``, committed under ``public/build``. Its manifest
  names each entry and asset after the source it came from (``src/main.ts``,
  ``src/images/logo.svg``) and maps it to the hashed file the build wrote; the application
  hands those files out itself under ``/build``, before routing, kept by browsers for good —
  a new build writes new names. Nothing else under ``public/build`` is handed out: not the
  manifest, not a source path (``/build/src/main.ts`` is a 404). While developing, with
  ``bunx --bun vite`` running in ``frontend/``, the entry tags load from the dev server
  instead: only in debug mode, and only once it answers.
- ``static`` — files no build writes, kept under ``public/static`` with their own names: only
  those the allow list matches are handed out, under ``/static``, revalidated by every
  browser (``ETag``, ``304``), since their names never change.
- ``cdn`` — illustrative: a host no request reaches here, ``cdn.bookshop.example``, standing
  for a CDN the shop would publish its printable catalogue on. One version for every path,
  written into the path; the layout only links to it, so no page ever loads from it.

A template asks ``asset("src/images/logo.svg")`` of the default package, ``app``, and
``asset("favicon.svg", "static")`` of another; ``bookshop debug:assets PATH`` shows what each
package makes of a path, and ``bookshop assets:check`` reads every manifest and finds every
file it names — run it once the frontend is built.
"""

from __future__ import annotations

from xtr_asset.bundle import AssetConfig, PackageConfig
from xtr_dependency_injection import configure

__all__ = ["asset"]


@configure
def asset() -> AssetConfig:
    """The frontend build, the unbuilt static files, and a CDN, with the build the default."""
    return AssetConfig(
        packages={
            "app": PackageConfig(
                manifest="%kernel.project_dir%/public/build/.vite/manifest.json",
                root="%kernel.project_dir%/public/build",
                url_prefix="/build",
                cache="immutable",
                dev_server="http://localhost:5173",
            ),
            "static": PackageConfig(
                root="%kernel.project_dir%/public/static",
                url_prefix="/static",
                allow=("favicon.svg", "site.webmanifest"),
                cache="validators",
            ),
            "cdn": PackageConfig(
                base_urls=("https://cdn.bookshop.example",),
                version="2026-12",
                version_format="{version}/{path}",
            ),
        },
        default_package="app",
    )
